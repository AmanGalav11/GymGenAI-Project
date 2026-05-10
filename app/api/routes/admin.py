import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.user import User
from app.models.membership import Membership, Plan
from app.models.chat import Offer, AdminEvent
from app.core.deps import require_admin
from app.schemas.admin import PlanCreate, PlanResponse, OfferCreate, OfferResponse
from datetime import datetime, timezone

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/members")
async def list_members(
    page: int = Query(1, ge=1), size: int = Query(20, le=100),
    search: str = Query(""),
    admin=Depends(require_admin), db: AsyncSession = Depends(get_db),
):
    stmt = select(User).where(User.role == "MEMBER")
    if search:
        stmt = stmt.where(User.name.ilike(f"%{search}%") | User.email.ilike(f"%{search}%"))
    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
    stmt = stmt.offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    users = result.scalars().all()
    return {"total": total, "page": page, "items": [{"id": u.id, "name": u.name, "email": u.email, "created_at": u.created_at} for u in users]}


@router.get("/member/{user_id}")
async def get_member(user_id: str, admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="User not found")
    stmt = select(Membership).where(Membership.user_id == user_id).order_by(Membership.start_date.desc()).limit(1)
    result = await db.execute(stmt)
    membership = result.scalar_one_or_none()
    return {"user": {"id": user.id, "name": user.name, "email": user.email}, "membership": membership}


@router.get("/plans", response_model=list[PlanResponse])
async def list_plans(admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Plan))
    return result.scalars().all()


@router.post("/plans", response_model=PlanResponse, status_code=201)
async def create_plan(body: PlanCreate, admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    plan = Plan(id=str(uuid.uuid4()), **body.model_dump())
    db.add(plan)
    await db.commit()
    await db.refresh(plan)
    _log_event(db, admin["sub"], "create_plan", plan.id)
    return plan


@router.put("/plans/{plan_id}", response_model=PlanResponse)
async def update_plan(plan_id: str, body: PlanCreate, admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    plan = await db.get(Plan, plan_id)
    if not plan:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Plan not found")
    for k, v in body.model_dump().items():
        setattr(plan, k, v)
    await db.commit()
    await db.refresh(plan)
    return plan


@router.get("/offers", response_model=list[OfferResponse])
async def list_offers(admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Offer))
    return result.scalars().all()


@router.post("/offers", response_model=OfferResponse, status_code=201)
async def create_offer(body: OfferCreate, admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    offer = Offer(id=str(uuid.uuid4()), **body.model_dump())
    db.add(offer)
    await db.commit()
    await db.refresh(offer)
    return offer


@router.put("/offers/{offer_id}", response_model=OfferResponse)
async def update_offer(offer_id: str, body: OfferCreate, admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    offer = await db.get(Offer, offer_id)
    if not offer:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Offer not found")
    for k, v in body.model_dump().items():
        setattr(offer, k, v)
    await db.commit()
    await db.refresh(offer)
    return offer


@router.get("/analytics/summary")
async def analytics_summary(admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    total_members = await db.scalar(select(func.count(User.id)).where(User.role == "MEMBER"))
    active_trials = await db.scalar(select(func.count(Membership.id)).where(Membership.status == "trial"))
    active_paid = await db.scalar(select(func.count(Membership.id)).where(Membership.status == "active"))
    return {"total_members": total_members, "active_trials": active_trials, "active_paid": active_paid}


def _log_event(db: AsyncSession, admin_id: str, action: str, target: str):
    event = AdminEvent(id=str(uuid.uuid4()), admin_id=admin_id, action=action, target=target)
    db.add(event)
