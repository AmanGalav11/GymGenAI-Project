import uuid
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.user import User
from app.models.profile import Profile
from app.models.membership import Membership
from app.core.security import hash_password, verify_password, create_access_token
from app.core.deps import get_current_user
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(User).where(User.email == body.email))
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        id=str(uuid.uuid4()),
        email=body.email,
        password_hash=hash_password(body.password),
        name=body.name,
        role="MEMBER",
    )
    db.add(user)

    profile = Profile(
        user_id=user.id,
        gender=body.gender,
        dob=body.dob,
        height_cm=body.height_cm,
        weight_kg=body.weight_kg,
        activity_level=body.activity_level,
        goal=body.goal,
        dietary_prefs=body.dietary_prefs,
        allergies=body.allergies or [],
    )
    db.add(profile)

    today = date.today()
    membership = Membership(
        id=str(uuid.uuid4()),
        user_id=user.id,
        start_date=today,
        trial_end_date=today + timedelta(days=90),
        status="trial",
    )
    db.add(membership)
    await db.commit()

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.email == body.email))
    if not user or not verify_password(body.password, user.password_hash or ""):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token)


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await db.get(User, current_user["sub"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}


@router.post("/forgot")
async def forgot_password(db: AsyncSession = Depends(get_db)):
    # In production: generate reset token, send email via SES/SendGrid
    return {"message": "If that email exists, a reset link has been sent"}


@router.post("/reset")
async def reset_password():
    return {"message": "Password reset — implement token verification"}
