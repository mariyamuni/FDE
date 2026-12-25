from typing import Annotated

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


class InvoiceInput(BaseModel):
    customer_name: str = Field(min_length=1)
    customer_email: str = Field(min_length=1)
    invoice_date: str = Field(min_length=1)
    due_date: str = Field(min_length=1)
    status: str = Field(min_length=1)
    description: str = ""
    amount: float = Field(gt=0)


class Invoice(InvoiceInput):
    invoice_id: int


app = FastAPI(title="Invoice Manager API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:8082",
        "http://127.0.0.1:8082",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

invoices: list[Invoice] = [
    Invoice(
        invoice_id=1001,
        customer_name="Avery Chen",
        customer_email="avery.chen@example.com",
        invoice_date="2026-12-10",
        due_date="2026-12-24",
        status="Paid",
        description="Monthly consulting services",
        amount=2450.00,
    ),
    Invoice(
        invoice_id=1002,
        customer_name="Morgan Blake",
        customer_email="morgan.blake@example.com",
        invoice_date="2026-12-18",
        due_date="2027-01-17",
        status="Pending",
        description="Product strategy workshop",
        amount=3200.00,
    ),
    Invoice(
        invoice_id=1003,
        customer_name="Jordan Silva",
        customer_email="jordan.silva@example.com",
        invoice_date="2026-12-22",
        due_date="2027-01-05",
        status="Overdue",
        description="Application development retainer",
        amount=1875.50,
    ),
]
next_invoice_id = 1004


@app.get("/invoices", response_model=list[Invoice])
def list_invoices() -> list[Invoice]:
    return invoices


@app.get("/invoices/{invoice_id}", response_model=Invoice)
def get_invoice(invoice_id: Annotated[int, Field(gt=0)]) -> Invoice:
    for invoice in invoices:
        if invoice.invoice_id == invoice_id:
            return invoice
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")


@app.put("/invoices/{invoice_id}", response_model=Invoice)
def update_invoice(
    invoice_id: Annotated[int, Field(gt=0)],
    changes: InvoiceInput,
) -> Invoice:
    for index, invoice in enumerate(invoices):
        if invoice.invoice_id == invoice_id:
            updated = Invoice(invoice_id=invoice_id, **changes.model_dump())
            invoices[index] = updated
            return updated
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: Annotated[int, Field(gt=0)]) -> dict[str, int]:
    for index, invoice in enumerate(invoices):
        if invoice.invoice_id == invoice_id:
            invoices.pop(index)
            return {"deleted": invoice_id}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
