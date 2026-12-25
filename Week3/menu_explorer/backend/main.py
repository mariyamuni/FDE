from typing import Annotated

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


class SavedMealInput(BaseModel):
    meal_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    category: str = ""
    area: str = ""
    thumbnail: str = ""
    ingredients: list[str] = Field(default_factory=list)


class SavedMeal(SavedMealInput):
    id: int


app = FastAPI(title="Menu Explorer API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5501",
        "http://127.0.0.1:5501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

menu: list[SavedMeal] = []
next_id = 1


@app.get("/menu", response_model=list[SavedMeal])
def get_menu() -> list[SavedMeal]:
    return menu


@app.post("/menu", response_model=SavedMeal, status_code=status.HTTP_201_CREATED)
def add_to_menu(meal: SavedMealInput) -> SavedMeal:
    global next_id
    if any(saved.meal_id == meal.meal_id for saved in menu):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Meal is already on the menu")
    saved = SavedMeal(id=next_id, **meal.model_dump())
    menu.append(saved)
    next_id += 1
    return saved


@app.delete("/menu/{menu_id}")
def remove_from_menu(menu_id: Annotated[int, Field(gt=0)]) -> dict[str, int]:
    for index, meal in enumerate(menu):
        if meal.id == menu_id:
            menu.pop(index)
            return {"deleted": menu_id}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
