from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.profile import Profile
from app.models.nutrition import DietTarget
from app.core.deps import require_member
from app.schemas.profile import ProfileUpdate, ProfileResponse
from app.services.calorie_engine import recompute_targets
from datetime import date
import uuid

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
async def get_profile(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    profile = await db.get(Profile, user["sub"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("", response_model=ProfileResponse)
async def update_profile(body: ProfileUpdate, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    profile = await db.get(Profile, user["sub"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(profile, field, value)
    await db.commit()
    await db.refresh(profile)

    # Recompute targets if enough data
    if all([profile.weight_kg, profile.height_cm, profile.dob, profile.gender, profile.activity_level, profile.goal]):
        t = recompute_targets({
            "weight_kg": profile.weight_kg, "height_cm": profile.height_cm,
            "dob": profile.dob, "gender": profile.gender,
            "activity_level": profile.activity_level, "goal": profile.goal,
        })
        target = DietTarget(id=str(uuid.uuid4()), user_id=user["sub"], date_effective=date.today(), **t)
        db.add(target)
        await db.commit()

    return profile
