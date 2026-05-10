import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.membership import Membership, Plan, Payment
from app.core.deps import require_member
from app.services.payment import create_checkout_session, verify_stripe_webhook
from datetime import date

router = APIRouter(tags=["membership"])


@router.get("/membership/plans")
async def list_plans(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Plan).where(Plan.is_active == True))
    plans = result.scalars().all()
    return [{"id": p.id, "name": p.name, "price_cents": p.price_cents,
             "billing_period": p.billing_period, "description": p.description,
             "is_active": p.is_active} for p in plans]


@router.get("/membership")
async def get_membership(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(Membership).where(Membership.user_id == user["sub"]).order_by(Membership.start_date.desc()).limit(1)
    result = await db.execute(stmt)
    m = result.scalar_one_or_none()
    if not m:
        raise HTTPException(status_code=404, detail="No membership found")
    is_trial_active = m.status == "trial" and date.today() <= m.trial_end_date
    return {
        "id": m.id, "status": m.status, "start_date": m.start_date,
        "trial_end_date": m.trial_end_date, "plan_id": m.plan_id,
        "is_trial_active": is_trial_active,
    }


@router.post("/membership/upgrade")
async def upgrade_membership(body: dict, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    plan_id = body.get("plan_id")
    plan = await db.get(Plan, plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(status_code=404, detail="Plan not found or inactive")
    result = await create_checkout_session(user["sub"], plan_id, plan.price_cents, plan.currency)
    return result


@router.post("/membership/cancel")
async def cancel_membership(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(Membership).where(Membership.user_id == user["sub"]).order_by(Membership.start_date.desc()).limit(1)
    result = await db.execute(stmt)
    m = result.scalar_one_or_none()
    if m:
        m.status = "canceled"
        await db.commit()
    return {"message": "Membership canceled"}


@router.post("/payments/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = verify_stripe_webhook(payload, sig)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid webhook")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session["metadata"]["user_id"]
        plan_id = session["metadata"]["plan_id"]
        stmt = select(Membership).where(Membership.user_id == user_id).order_by(Membership.start_date.desc()).limit(1)
        result = await db.execute(stmt)
        m = result.scalar_one_or_none()
        if m:
            m.status = "active"
            m.plan_id = plan_id
        payment = Payment(
            id=str(uuid.uuid4()), user_id=user_id, plan_id=plan_id,
            provider="stripe", status="paid",
            amount_cents=session.get("amount_total", 0),
        )
        db.add(payment)
        await db.commit()
    return {"received": True}
