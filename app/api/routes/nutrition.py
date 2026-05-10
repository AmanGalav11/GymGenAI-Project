from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import date, datetime, timezone
from app.db.session import get_db
from app.models.nutrition import FoodItem, MealLog, DietNote, DietTarget, DietPlan
from app.core.deps import require_member
from app.schemas.nutrition import MealLogCreate, MealLogResponse, DietNoteCreate, DietNoteResponse, FoodItemResponse
from app.services.azure_ai import send_message
import uuid

router = APIRouter(tags=["nutrition"])


@router.get("/foods", response_model=list[FoodItemResponse])
async def search_foods(query: str = Query("", min_length=0), db: AsyncSession = Depends(get_db), _=Depends(require_member)):
    stmt = select(FoodItem).where(FoodItem.name.ilike(f"%{query}%")).limit(30)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/foods/lookup")
async def lookup_food_nutrition(name: str = Query(...), qty: float = Query(100.0), _=Depends(require_member)):
    import json, re
    prompt = (
        f"Nutritional values per 100g (or 100ml if liquid) for '{name}'. "
        "Also tell me the best measurement unit for this food: 'g' for solids, 'ml' for liquids, 'pcs' for countable items (roti, egg, banana etc). "
        "If 'pcs', give typical weight of 1 piece in grams and a short label (e.g. '1 medium roti'). "
        "Reply ONLY with valid JSON with keys: kcal, protein_g, carbs_g, fats_g, fiber_g, unit (g/ml/pcs), weight_per_piece (number or null), piece_label (string or null). No explanation."
    )
    result = await send_message([{"role": "user", "content": prompt}])
    content = result["content"].strip()
    content = re.sub(r"^```[a-z]*\n?", "", content)
    content = re.sub(r"\n?```$", "", content)
    try:
        data = json.loads(content)
        ratio = qty / 100
        return {
            "name": name,
            "qty_g": qty,
            "suggested_unit": data.get("unit", "g"),
            "weight_per_piece": data.get("weight_per_piece"),
            "piece_label": data.get("piece_label"),
            "kcal_per_100": round(float(data.get("kcal", 0)), 1),
            "protein_per_100": round(float(data.get("protein_g", 0)), 1),
            "carbs_per_100": round(float(data.get("carbs_g", 0)), 1),
            "fats_per_100": round(float(data.get("fats_g", 0)), 1),
            "fiber_per_100": round(float(data.get("fiber_g", 0)), 1),
            "kcal_for_qty": round(float(data.get("kcal", 0)) * ratio, 1),
            "protein_for_qty": round(float(data.get("protein_g", 0)) * ratio, 1),
            "carbs_for_qty": round(float(data.get("carbs_g", 0)) * ratio, 1),
            "fats_for_qty": round(float(data.get("fats_g", 0)) * ratio, 1),
        }
    except Exception:
        from fastapi import HTTPException
        raise HTTPException(status_code=502, detail=f"Could not parse nutrition data. Raw: {content[:200]}")


@router.get("/exercises/image")
async def exercise_image(q: str = Query(...), _=Depends(require_member)):
    import httpx
    from fastapi.responses import Response
    from fastapi import HTTPException
    base = "https://wger.de"
    async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
        for term in [q, q.split()[0]]:
            try:
                r = await client.get(f"{base}/api/v2/exercise/search/?term={term}&language=english&format=json")
                if r.status_code != 200:
                    continue
                # find first suggestion that has an image
                for s in r.json().get("suggestions", []):
                    img_path = s.get("data", {}).get("image")
                    if img_path:
                        img = await client.get(base + img_path)
                        if img.status_code == 200:
                            return Response(content=img.content, media_type=img.headers.get("content-type", "image/png"))
            except Exception:
                continue
    raise HTTPException(status_code=404, detail="Image not found")


@router.get("/videos/search")
async def search_videos(q: str = Query(..., min_length=1), _=Depends(require_member)):
    import httpx, json, re
    from app.core.config import get_settings
    s = get_settings()

    results = []

    # ── YouTube Data API v3 ──────────────────────────────────
    yt_key = getattr(s, 'youtube_api_key', '').strip() if hasattr(s, 'youtube_api_key') else ''
    if yt_key:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": f"{q} exercise tutorial proper form",
                    "type": "video",
                    "maxResults": 5,
                    "videoCategoryId": "17",
                    "relevanceLanguage": "en",
                    "key": yt_key,
                }
            )
            if r.status_code == 200:
                for item in r.json().get("items", []):
                    vid_id = item["id"]["videoId"]
                    snip = item["snippet"]
                    results.append({
                        "video_id": vid_id,
                        "title": snip["title"],
                        "channel": snip["channelTitle"],
                        "thumbnail": snip["thumbnails"]["medium"]["url"],
                        "url": f"https://www.youtube.com/watch?v={vid_id}",
                        "embed_url": f"https://www.youtube.com/embed/{vid_id}",
                        "published": snip["publishedAt"][:10],
                    })

    # ── Fallback: curated YouTube search links (no API key needed) ──
    if not results:
        search_query = q.replace(' ', '+')
        results = [{
            "video_id": None,
            "title": f"{q} — Exercise Tutorial & Proper Form",
            "channel": "YouTube Search",
            "thumbnail": None,
            "url": f"https://www.youtube.com/results?search_query={search_query}+exercise+tutorial+proper+form",
            "embed_url": None,
            "published": None,
        }]

    # ── AI tips for this exercise ────────────────────────────
    prompt = (
        f"Give me 4 expert tips for '{q}' exercise. "
        "Reply ONLY as a JSON array of strings. Each tip max 15 words. No explanation."
    )
    ai_result = await send_message([{"role": "user", "content": prompt}])
    tips = []
    try:
        content = ai_result["content"].strip()
        content = re.sub(r"^```[a-z]*\n?", "", content)
        content = re.sub(r"\n?```$", "", content)
        tips = json.loads(content)
    except Exception:
        tips = ["Focus on proper form over heavy weight.",
                "Breathe out on exertion, breathe in on release.",
                "Warm up before starting any exercise.",
                "Rest 48 hours before training the same muscle again."]

    return {"query": q, "videos": results, "tips": tips}


@router.get("/exercises/search")
async def search_exercises(q: str = Query(..., min_length=1), _=Depends(require_member)):
    import json, re
    prompt = (
        f"List 5 exercises for '{q}'. "
        "Reply ONLY with a valid JSON array. Each item must have: "
        "name (string), muscle_group (string), difficulty (Beginner/Intermediate/Advanced), "
        "equipment (string or 'None'), duration (string e.g. '3 sets x 12 reps'), "
        "calories_burned (string e.g. '50-80 kcal'), "
        "how_to (array of 3-4 short step strings), "
        "benefits (array of 2-3 short strings), "
        "tips (string), "
        "image_query (short 2-3 word gym/fitness search term for this exercise e.g. 'plank core exercise'). No explanation, just the JSON array."
    )
    result = await send_message([{"role": "user", "content": prompt}])
    content = result["content"].strip()
    content = re.sub(r"^```[a-z]*\n?", "", content)
    content = re.sub(r"\n?```$", "", content)
    try:
        return json.loads(content)
    except Exception:
        from fastapi import HTTPException
        raise HTTPException(status_code=502, detail=f"Could not parse exercises. Raw: {content[:300]}")

@router.get("/targets")
async def get_targets(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(DietTarget).where(DietTarget.user_id == user["sub"]).order_by(DietTarget.date_effective.desc()).limit(1)
    result = await db.execute(stmt)
    target = result.scalar_one_or_none()
    if not target:
        from app.models.profile import Profile
        from app.services.calorie_engine import recompute_targets
        profile = await db.get(Profile, user["sub"])
        if profile and all([profile.weight_kg, profile.height_cm, profile.gender, profile.activity_level, profile.goal]):
            t = recompute_targets({
                "weight_kg": profile.weight_kg, "height_cm": profile.height_cm,
                "dob": profile.dob, "gender": profile.gender,
                "activity_level": profile.activity_level, "goal": profile.goal,
            })
            target = DietTarget(id=str(uuid.uuid4()), user_id=user["sub"], date_effective=date.today(), **t)
            db.add(target)
            await db.commit()
        else:
            return {}
    return {
        "tdee": target.tdee, "target_calories": target.target_calories,
        "protein_g": target.protein_g, "carbs_g": target.carbs_g,
        "fats_g": target.fats_g, "macro_split": target.macro_split,
    }


@router.get("/meals", response_model=list[MealLogResponse])
async def get_meals(date_str: str = Query(alias="date", default=None), user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(MealLog).where(MealLog.user_id == user["sub"])
    if date_str:
        d = date.fromisoformat(date_str)
        start = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
        end = datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc)
        stmt = stmt.where(and_(MealLog.logged_at >= start, MealLog.logged_at <= end))
    result = await db.execute(stmt.order_by(MealLog.logged_at))
    return result.scalars().all()


@router.post("/meals", response_model=MealLogResponse, status_code=201)
async def add_meal(body: MealLogCreate, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    totals = None
    if body.food_item_id:
        food = await db.get(FoodItem, body.food_item_id)
        if food:
            # quantity_g overrides servings-based calc if provided
            if body.quantity_g and food.serving_qty > 0:
                ratio = body.quantity_g / food.serving_qty
            else:
                ratio = body.servings
            totals = {
                "kcal": round(food.kcal_per_serv * ratio, 1),
                "protein_g": round(food.protein_g * ratio, 1),
                "carbs_g": round(food.carbs_g * ratio, 1),
                "fats_g": round(food.fats_g * ratio, 1),
            }
            body.custom_json = {"name": food.name, "qty_g": body.quantity_g or round(food.serving_qty * ratio, 1)}
    elif body.custom_json:
        c = body.custom_json
        qty = body.quantity_g or 100
        ratio = qty / 100
        totals = {
            "kcal": round(float(c.get("kcal_per_100", 0)) * ratio, 1),
            "protein_g": round(float(c.get("protein_per_100", 0)) * ratio, 1),
            "carbs_g": round(float(c.get("carbs_per_100", 0)) * ratio, 1),
            "fats_g": round(float(c.get("fats_per_100", 0)) * ratio, 1),
        }
        body.custom_json["totals"] = totals
    log = MealLog(
        id=str(uuid.uuid4()),
        user_id=user["sub"],
        food_item_id=body.food_item_id,
        custom_json=body.custom_json,
        servings=body.servings,
        meal_type=body.meal_type,
        logged_at=body.logged_at or datetime.now(timezone.utc),
        totals_cache=totals,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log


@router.delete("/meals/{meal_id}", status_code=204)
async def delete_meal(meal_id: str, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    log = await db.get(MealLog, meal_id)
    if not log or log.user_id != user["sub"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Meal not found")
    await db.delete(log)
    await db.commit()


@router.get("/notes", response_model=list[DietNoteResponse])
async def get_notes(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(DietNote).where(DietNote.user_id == user["sub"]).order_by(DietNote.date.desc()).limit(30)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/notes", response_model=DietNoteResponse, status_code=201)
async def create_note(body: DietNoteCreate, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    note = DietNote(id=str(uuid.uuid4()), user_id=user["sub"], **body.model_dump())
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note


@router.put("/notes/{note_id}", response_model=DietNoteResponse)
async def update_note(note_id: str, body: DietNoteCreate, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    note = await db.get(DietNote, note_id)
    if not note or note.user_id != user["sub"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Note not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(note, k, v)
    await db.commit()
    await db.refresh(note)
    return note


@router.post("/diet/plan/generate")
async def generate_diet_plan(body: dict | None = None, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    from app.models.profile import Profile
    if body is None:
        body = {}
    profile = await db.get(Profile, user["sub"])
    weight = profile.weight_kg if profile else "unknown"
    height = profile.height_cm if profile else "unknown"
    goal = profile.goal if profile else "maintain"
    prefs = profile.dietary_prefs if profile else "none"
    allergies = ", ".join(profile.allergies) if profile and profile.allergies else "none"
    custom_request = body.get("custom_request", "").strip() if body else ""
    extra = f" Additional request: {custom_request}" if custom_request else ""
    prompt = (
        f"Create a concise 7-day Indian diet plan. Stats: {weight}kg, {height}cm, goal={goal}, diet={prefs}, allergies={allergies}.{extra} "
        f"For each day list: Breakfast, Lunch, Dinner, Snack — one line each with food name and (kcal, protein). Keep it brief."
    )
    result = await send_message([{"role": "user", "content": prompt}])
    plan = DietPlan(id=str(uuid.uuid4()), user_id=user["sub"], plan_json={"raw": result["content"]}, generated_by="ai")
    db.add(plan)
    await db.commit()
    return {"plan_id": plan.id, "content": result["content"]}


@router.get("/diet/plan")
async def get_diet_plan(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(DietPlan).where(DietPlan.user_id == user["sub"]).order_by(DietPlan.created_at.desc()).limit(1)
    result = await db.execute(stmt)
    plan = result.scalar_one_or_none()
    return plan


@router.put("/diet/plan")
async def update_diet_plan(body: dict, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    stmt = select(DietPlan).where(DietPlan.user_id == user["sub"]).order_by(DietPlan.created_at.desc()).limit(1)
    result = await db.execute(stmt)
    plan = result.scalar_one_or_none()
    if not plan:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="No plan found")
    plan.plan_json = body.get("plan_json", plan.plan_json)
    plan.locked = body.get("locked", plan.locked)
    await db.commit()
    return plan
