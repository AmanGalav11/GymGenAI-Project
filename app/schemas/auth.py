from pydantic import BaseModel, EmailStr, field_validator
from datetime import date
from typing import Optional


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    gender: str
    dob: date
    height_cm: float
    weight_kg: float
    activity_level: str
    goal: str
    dietary_prefs: Optional[str] = None
    allergies: Optional[list[str]] = None

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
