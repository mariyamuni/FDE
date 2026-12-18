from pydantic import BaseModel, Field


class Expense(BaseModel):
    id: int
    employee: str | None = None
    category: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    status: str = "PENDING"
