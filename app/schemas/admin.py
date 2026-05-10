from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PlanCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price_cents: int
    currency: str = "USD"
    billing_period: str = "monthly"
    is_active: bool = True


class PlanResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    price_cents: int
    currency: str
    billing_period: str
    is_active: bool

    model_config = {"from_attributes": True}


class OfferCreate(BaseModel):
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    starts_at: datetime
    ends_at: datetime
    audience_filter_json: Optional[dict] = None
    is_active: bool = True


class OfferResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    image_url: Optional[str]
    starts_at: datetime
    ends_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}
