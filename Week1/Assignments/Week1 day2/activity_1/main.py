import csv
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from threading import RLock
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt, ValidationError, model_validator


CSV_PATH = Path(__file__).resolve().parent / "enrollments.csv"
FIELDS = ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]
COURSE_FEES = {"Python": 12000, "Playwright": 15000, "FastAPI": 10000}
Course = Literal["Python", "Playwright", "FastAPI"]
Status = Literal["Active", "Completed", "Cancelled"]
NonEmpty = Annotated[str, Field(min_length=1)]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]
lock = RLock()


class EnrollmentInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_name: NonEmpty
    email: EmailStr
    course: Course
    fee_paid: NonNegativeInt

    @model_validator(mode="after")
    def check_fee(self):
        if self.fee_paid > COURSE_FEES[self.course]:
            raise ValueError("fee_paid cannot exceed the course fee")
        return self


class EnrollmentUpdate(EnrollmentInput):
    status: Status

    @model_validator(mode="after")
    def check_completed(self):
        if self.status == "Completed" and self.fee_paid != COURSE_FEES[self.course]:
            raise ValueError("Completed enrollments require the full course fee")
        return self


class EnrollmentPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_name: NonEmpty | None = None
    email: EmailStr | None = None
    course: Course | None = None
    fee_paid: NonNegativeInt | None = None
    status: Status | None = None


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
        row["fee_paid"] = int(row["fee_paid"])
    return rows


def find_row(rows, enrollment_id):
    for row in rows:
        if row["enrollment_id"] == enrollment_id:
            return row
    raise HTTPException(status_code=404, detail="Enrollment not found")


def check_unique_email(rows, email, enrollment_id=None):
    if any(row["email"].casefold() == email.casefold()
           and row["enrollment_id"] != enrollment_id for row in rows):
        raise HTTPException(status_code=409, detail="Email already exists")


def validate_update(values):
    try:
        return EnrollmentUpdate.model_validate(values)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors(include_context=False)) from error


@asynccontextmanager
async def lifespan(app):
    if not CSV_PATH.exists():
        write_rows([])
    yield


app = FastAPI(title="Course Enrollment API", lifespan=lifespan)


@app.get("/enrollments")
def list_enrollments(
    course: Course | None = None,
    status: Status | None = None,
    search: str | None = None,
    skip: Annotated[int, Query(ge=0, description="Number of matching records to skip")] = 0,
    limit: Annotated[int | None, Query(ge=1, description="Maximum records to return; omit for all")] = None,
):
    with lock:
        rows = read_rows()
    matches = [
        row for row in rows
        if (course is None or row["course"] == course)
        and (status is None or row["status"] == status)
        and (search is None or search.casefold() in row["student_name"].casefold())
    ]
    return matches[skip:] if limit is None else matches[skip:skip + limit]


@app.get("/enrollments/{enrollment_id}")
def get_enrollment(enrollment_id: str):
    with lock:
        return find_row(read_rows(), enrollment_id)


@app.post("/enrollments", status_code=201)
def create_enrollment(enrollment: EnrollmentInput):
    with lock:
        rows = read_rows()
        check_unique_email(rows, enrollment.email)
        row = {"enrollment_id": str(uuid4()), **enrollment.model_dump(), "status": "Active"}
        rows.append(row)
        write_rows(rows)
        return row


def update_enrollment(enrollment_id, changes):
    with lock:
        rows = read_rows()
        row = find_row(rows, enrollment_id)
        values = {field: row[field] for field in FIELDS if field != "enrollment_id"}
        values.update(changes)
        updated = validate_update(values)
        if row["status"] == "Cancelled" and updated.status != "Cancelled":
            raise HTTPException(status_code=409, detail="Cancelled enrollment cannot be reactivated")
        check_unique_email(rows, updated.email, enrollment_id)
        row.update(updated.model_dump())
        write_rows(rows)
        return row


@app.put("/enrollments/{enrollment_id}")
def replace_enrollment(enrollment_id: str, enrollment: EnrollmentUpdate):
    return update_enrollment(enrollment_id, enrollment.model_dump())


@app.patch("/enrollments/{enrollment_id}")
def patch_enrollment(enrollment_id: str, enrollment: EnrollmentPatch):
    return update_enrollment(enrollment_id, enrollment.model_dump(exclude_unset=True))


@app.delete("/enrollments/{enrollment_id}", status_code=204)
def delete_enrollment(enrollment_id: str):
    with lock:
        rows = read_rows()
        row = find_row(rows, enrollment_id)
        rows.remove(row)
        write_rows(rows)
    return Response(status_code=204)
