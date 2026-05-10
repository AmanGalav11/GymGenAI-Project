from pydantic import BaseModel
from datetime import date
from typing import Optional


class ProfileUpdate(BaseModel):
    gender: Optional[str] = None
    dob: Optional[date] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: Optional[str] = None
    goal: Optional[str] = None
    dietary_prefs: Optional[str] = None
    allergies: Optional[list[str]] = None
    timezone: Optional[str] = None


class ProfileResponse(BaseModel):
    user_id: str
    gender: Optional[str]
    dob: Optional[date]
    height_cm: Optional[float]
    weight_kg: Optional[float]
    activity_level: Optional[str]
    goal: Optional[str]
    dietary_prefs: Optional[str]
    allergies: Optional[list]
    timezone: str

    model_config = {"from_attributes": True}
