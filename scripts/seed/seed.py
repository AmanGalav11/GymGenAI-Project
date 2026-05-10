"""
Seed script — creates admin user, membership plans, and food items.
Run from the backend/ directory:
    python ../scripts/seed/seed.py
"""
import asyncio
import sys
import os
import uuid
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
from app.core.config import get_settings
from app.db.session import Base
from app.models.user import User
from app.models.profile import Profile
from app.models.membership import Plan, Membership
from app.models.nutrition import FoodItem
from app.core.security import hash_password

settings = get_settings()

PLANS = [
    {"name": "Basic", "description": "Access to core features", "price_cents": 999, "currency": "USD", "billing_period": "monthly"},
    {"name": "Pro", "description": "Full access + AI diet plans", "price_cents": 1999, "currency": "USD", "billing_period": "monthly"},
    {"name": "Annual Pro", "description": "Full access billed yearly", "price_cents": 14999, "currency": "USD", "billing_period": "yearly"},
]

FOOD_ITEMS = [
    {"name": "Chicken Breast (cooked)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 165, "protein_g": 31, "carbs_g": 0, "fats_g": 3.6, "fiber_g": 0, "sugar_g": 0, "sodium_mg": 74},
    {"name": "Brown Rice (cooked)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 112, "protein_g": 2.6, "carbs_g": 23.5, "fats_g": 0.9, "fiber_g": 1.8, "sugar_g": 0.4, "sodium_mg": 5},
    {"name": "Whole Egg", "serving_qty": 1, "serving_unit": "large", "kcal_per_serv": 72, "protein_g": 6.3, "carbs_g": 0.4, "fats_g": 5, "fiber_g": 0, "sugar_g": 0.2, "sodium_mg": 71},
    {"name": "Oats (dry)", "serving_qty": 40, "serving_unit": "g", "kcal_per_serv": 148, "protein_g": 5.4, "carbs_g": 25.6, "fats_g": 2.6, "fiber_g": 3.8, "sugar_g": 0.5, "sodium_mg": 2},
    {"name": "Banana", "serving_qty": 1, "serving_unit": "medium", "kcal_per_serv": 89, "protein_g": 1.1, "carbs_g": 23, "fats_g": 0.3, "fiber_g": 2.6, "sugar_g": 12, "sodium_mg": 1},
    {"name": "Greek Yogurt (plain)", "serving_qty": 170, "serving_unit": "g", "kcal_per_serv": 100, "protein_g": 17, "carbs_g": 6, "fats_g": 0.7, "fiber_g": 0, "sugar_g": 6, "sodium_mg": 65},
    {"name": "Almonds", "serving_qty": 28, "serving_unit": "g", "kcal_per_serv": 164, "protein_g": 6, "carbs_g": 6, "fats_g": 14, "fiber_g": 3.5, "sugar_g": 1.2, "sodium_mg": 0},
    {"name": "Salmon (cooked)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 208, "protein_g": 20, "carbs_g": 0, "fats_g": 13, "fiber_g": 0, "sugar_g": 0, "sodium_mg": 59},
    {"name": "Sweet Potato (baked)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 90, "protein_g": 2, "carbs_g": 21, "fats_g": 0.1, "fiber_g": 3.3, "sugar_g": 4.2, "sodium_mg": 36},
    {"name": "Broccoli (steamed)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 35, "protein_g": 2.4, "carbs_g": 7.2, "fats_g": 0.4, "fiber_g": 2.6, "sugar_g": 1.7, "sodium_mg": 41},
    {"name": "Paneer (cottage cheese)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 265, "protein_g": 18, "carbs_g": 3.4, "fats_g": 20, "fiber_g": 0, "sugar_g": 0, "sodium_mg": 400},
    {"name": "Dal (cooked lentils)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 116, "protein_g": 9, "carbs_g": 20, "fats_g": 0.4, "fiber_g": 7.9, "sugar_g": 1.8, "sodium_mg": 238},
    {"name": "Chapati / Roti", "serving_qty": 1, "serving_unit": "piece", "kcal_per_serv": 71, "protein_g": 2.5, "carbs_g": 15, "fats_g": 0.4, "fiber_g": 1.9, "sugar_g": 0.1, "sodium_mg": 120},
    {"name": "Milk (whole)", "serving_qty": 240, "serving_unit": "ml", "kcal_per_serv": 149, "protein_g": 8, "carbs_g": 12, "fats_g": 8, "fiber_g": 0, "sugar_g": 12, "sodium_mg": 105},
    {"name": "Whey Protein (1 scoop)", "serving_qty": 30, "serving_unit": "g", "kcal_per_serv": 120, "protein_g": 24, "carbs_g": 3, "fats_g": 1.5, "fiber_g": 0, "sugar_g": 2, "sodium_mg": 130},
    {"name": "Apple", "serving_qty": 1, "serving_unit": "medium", "kcal_per_serv": 95, "protein_g": 0.5, "carbs_g": 25, "fats_g": 0.3, "fiber_g": 4.4, "sugar_g": 19, "sodium_mg": 2},
    {"name": "Peanut Butter", "serving_qty": 32, "serving_unit": "g", "kcal_per_serv": 190, "protein_g": 7, "carbs_g": 7, "fats_g": 16, "fiber_g": 2, "sugar_g": 3, "sodium_mg": 140},
    {"name": "White Rice (cooked)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 130, "protein_g": 2.7, "carbs_g": 28, "fats_g": 0.3, "fiber_g": 0.4, "sugar_g": 0, "sodium_mg": 1},
    {"name": "Tuna (canned in water)", "serving_qty": 85, "serving_unit": "g", "kcal_per_serv": 100, "protein_g": 22, "carbs_g": 0, "fats_g": 1, "fiber_g": 0, "sugar_g": 0, "sodium_mg": 320},
    {"name": "Spinach (raw)", "serving_qty": 100, "serving_unit": "g", "kcal_per_serv": 23, "protein_g": 2.9, "carbs_g": 3.6, "fats_g": 0.4, "fiber_g": 2.2, "sugar_g": 0.4, "sodium_mg": 79},
]


async def seed():
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    engine = create_async_engine(settings.database_url, connect_args=connect_args)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as db:
        # Admin user
        existing = await db.scalar(select(User).where(User.email == "admin@gymgenai.com"))
        if not existing:
            admin = User(
                id=str(uuid.uuid4()),
                email="admin@gymgenai.com",
                password_hash=hash_password("Admin@1234"),
                name="GymGenAI Admin",
                role="ADMIN",
            )
            db.add(admin)
            db.add(Profile(user_id=admin.id))
            print("[OK] Admin user created  ->  admin@gymgenai.com / Admin@1234")
        else:
            print("[OK] Admin user already exists")

        # Demo member
        existing_member = await db.scalar(select(User).where(User.email == "member@gymgenai.com"))
        if not existing_member:
            member = User(
                id=str(uuid.uuid4()),
                email="member@gymgenai.com",
                password_hash=hash_password("Member@1234"),
                name="Demo Member",
                role="MEMBER",
            )
            db.add(member)
            db.add(Profile(
                user_id=member.id,
                gender="male",
                height_cm=175,
                weight_kg=75,
                activity_level="moderate",
                goal="maintain",
                dietary_prefs="non-veg",
                allergies=[],
            ))
            today = date.today()
            db.add(Membership(
                id=str(uuid.uuid4()),
                user_id=member.id,
                start_date=today,
                trial_end_date=today + timedelta(days=90),
                status="trial",
            ))
            print("[OK] Demo member created  ->  member@gymgenai.com / Member@1234")
        else:
            print("[OK] Demo member already exists")

        # Plans
        for p in PLANS:
            exists = await db.scalar(select(Plan).where(Plan.name == p["name"]))
            if not exists:
                db.add(Plan(id=str(uuid.uuid4()), **p))
        print(f"[OK] {len(PLANS)} plans seeded")

        # Food items
        count = 0
        for f in FOOD_ITEMS:
            exists = await db.scalar(select(FoodItem).where(FoodItem.name == f["name"]))
            if not exists:
                db.add(FoodItem(id=str(uuid.uuid4()), **f))
                count += 1
        print(f"[OK] {count} food items seeded")

        await db.commit()

    await engine.dispose()
    print("\nSeed complete!")


if __name__ == "__main__":
    asyncio.run(seed())
