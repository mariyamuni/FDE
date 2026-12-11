import csv
import os
import tempfile
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from threading import RLock
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError


CSV_PATH = Path(__file__).resolve().parent / "inventory.csv"
FIELDS = ["product_id", "product_name", "category", "unit_price", "quantity", "reorder_level"]
NonEmpty = Annotated[str, Field(min_length=1)]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]
PositiveInt = Annotated[StrictInt, Field(gt=0)]
Price = Annotated[Decimal, Field(gt=0, decimal_places=2, allow_inf_nan=False)]
lock = RLock()


class ProductInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_name: NonEmpty
    category: NonEmpty
    unit_price: Price
    quantity: NonNegativeInt
    reorder_level: NonNegativeInt


class ProductPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_name: NonEmpty | None = None
    category: NonEmpty | None = None
    unit_price: Price | None = None
    quantity: NonNegativeInt | None = None
    reorder_level: NonNegativeInt | None = None


class StockChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: PositiveInt


def write_rows(rows):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8", dir=CSV_PATH.parent, delete=False
        ) as file:
            temp_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_path, CSV_PATH)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def read_rows():
    with CSV_PATH.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["unit_price"] = Decimal(row["unit_price"])
        row["quantity"] = int(row["quantity"])
        row["reorder_level"] = int(row["reorder_level"])
    return rows


def product_response(row):
    return {**row, "unit_price": float(row["unit_price"])}


def find_row(rows, product_id):
    for row in rows:
        if row["product_id"] == product_id:
            return row
    raise HTTPException(status_code=404, detail="Product not found")


def check_unique_name(rows, name, product_id=None):
    if any(row["product_name"].casefold() == name.casefold()
           and row["product_id"] != product_id for row in rows):
        raise HTTPException(status_code=409, detail="Product name already exists")


def validate_update(values):
    try:
        return ProductInput.model_validate(values)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors(include_context=False)) from error


@asynccontextmanager
async def lifespan(app):
    if not CSV_PATH.exists():
        write_rows([])
    yield


app = FastAPI(title="Inventory and Stock API", lifespan=lifespan)


@app.get("/products")
def list_products(
    category: str | None = None,
    low_stock: bool | None = None,
    skip: Annotated[int, Query(ge=0, description="Number of matching records to skip")] = 0,
    limit: Annotated[int | None, Query(ge=1, description="Maximum records to return; omit for all")] = None,
):
    with lock:
        rows = read_rows()
    matches = [
        product_response(row) for row in rows
        if (category is None or row["category"].casefold() == category.casefold())
        and (low_stock is None or (row["quantity"] <= row["reorder_level"]) == low_stock)
    ]
    return matches[skip:] if limit is None else matches[skip:skip + limit]


@app.get("/products/{product_id}")
def get_product(product_id: str):
    with lock:
        return product_response(find_row(read_rows(), product_id))


@app.post("/products", status_code=201)
def create_product(product: ProductInput):
    with lock:
        rows = read_rows()
        check_unique_name(rows, product.product_name)
        row = {"product_id": str(uuid4()), **product.model_dump()}
        rows.append(row)
        write_rows(rows)
        return product_response(row)


def update_product(product_id, changes):
    with lock:
        rows = read_rows()
        row = find_row(rows, product_id)
        values = {field: row[field] for field in FIELDS if field != "product_id"}
        values.update(changes)
        updated = validate_update(values)
        check_unique_name(rows, updated.product_name, product_id)
        row.update(updated.model_dump())
        write_rows(rows)
        return product_response(row)


@app.put("/products/{product_id}")
def replace_product(product_id: str, product: ProductInput):
    return update_product(product_id, product.model_dump())


@app.patch("/products/{product_id}")
def patch_product(product_id: str, product: ProductPatch):
    return update_product(product_id, product.model_dump(exclude_unset=True))


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: str):
    with lock:
        rows = read_rows()
        row = find_row(rows, product_id)
        if row["quantity"] != 0:
            raise HTTPException(status_code=409, detail="Product still has stock")
        rows.remove(row)
        write_rows(rows)
    return Response(status_code=204)


@app.post("/products/{product_id}/sell")
def sell_product(product_id: str, stock: StockChange):
    with lock:
        rows = read_rows()
        row = find_row(rows, product_id)
        if stock.quantity > row["quantity"]:
            raise HTTPException(status_code=409, detail="Insufficient stock")
        row["quantity"] -= stock.quantity
        total_amount = row["unit_price"] * stock.quantity
        write_rows(rows)
        return {
            "product_id": product_id,
            "sold_quantity": stock.quantity,
            "remaining_quantity": row["quantity"],
            "total_amount": float(total_amount),
        }


@app.post("/products/{product_id}/restock")
def restock_product(product_id: str, stock: StockChange):
    with lock:
        rows = read_rows()
        row = find_row(rows, product_id)
        row["quantity"] += stock.quantity
        write_rows(rows)
        return {
            "product_id": product_id,
            "added_quantity": stock.quantity,
            "new_quantity": row["quantity"],
        }
