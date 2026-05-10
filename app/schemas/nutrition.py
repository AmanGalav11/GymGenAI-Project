from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional


class MealLogCreate(BaseModel):
    food_item_id: Optional[str] = None
    custom_json: Optional[dict] = None
    servings: float = 1.0
    quantity_g: Optional[float] = None
    meal_type: str = "snack"
    logged_at: Optional[datetime] = None


class MealLogResponse(BaseModel):
    id: str
    food_item_id: Optional[str]
    custom_json: Optional[dict]
    servings: float
    meal_type: str
    logged_at: datetime
    totals_cache: Optional[dict]

    model_config = {"from_attributes": True}


class DietNoteCreate(BaseModel):
    date: date
    text: Optional[str] = None
    mood: Optional[str] = None
    energy: Optional[int] = None
    sleep_hours: Optional[float] = None


class DietNoteResponse(BaseModel):
    id: str
    date: date
    text: Optional[str]
    mood: Optional[str]
    energy: Optional[int]
    sleep_hours: Optional[float]

    model_config = {"from_attributes": True}


class FoodItemResponse(BaseModel):
    id: str
    name: str
    brand: Optional[str]
    serving_qty: float
    serving_unit: str
    kcal_per_serv: float
    protein_g: float
    carbs_g: float
    fats_g: float
    fiber_g: float
    sugar_g: float
    sodium_mg: float

    model_config = {"from_attributes": True}
