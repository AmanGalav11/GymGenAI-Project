# GymGenAI — AI-Powered Gym & Nutrition Trainer

A full-stack AI fitness assistant built with **FastAPI + SQLite/PostgreSQL + Azure OpenAI**.

---

## Project Structure

```
GymTrainer/
├── backend/                  # FastAPI backend
│   ├── app/
│   │   ├── api/routes/       # auth, profile, nutrition, membership, chat, admin
│   │   ├── core/             # config, security, deps
│   │   ├── db/               # SQLAlchemy async session
│   │   ├── models/           # ORM models
│   │   ├── schemas/          # Pydantic schemas
│   │   └── services/         # azure_ai, calorie_engine, payment
│   ├── alembic/              # DB migrations
│   ├── tests/                # pytest test suite
│   └── requirements.txt
├── scripts/seed/seed.py      # DB seeder (admin + member + food items + plans)
├── docs/postman/             # Postman collection
├── infra/docker/             # Dockerfile + docker-compose
└── .env                      # Local environment config
```

---

## Quick Start (Local — Python only, no Docker needed)

### 1. Create & activate virtual environment

```bash
cd GymTrainer/backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

The `.env` file at the project root is pre-configured for local SQLite dev.
Fill in your Azure OpenAI credentials when ready:

```env
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_API_KEY=<your-key>
AZURE_OPENAI_DEPLOYMENT=gpt-4o
```

### 4. Seed the database

```bash
# From the backend/ directory
python ../scripts/seed/seed.py
```

This creates:
- **Admin**: `admin@gymgenai.com` / `Admin@1234`
- **Member**: `member@gymgenai.com` / `Member@1234`
- 3 membership plans
- 20 food items

### 5. Run the server

```bash
# From the backend/ directory
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs
Health check: http://localhost:8000/health

---

## Running Tests

```bash
# From the backend/ directory
pytest -v
```

Tests use a separate `test_gymgenai.db` SQLite file that is auto-created and cleaned up.

---

## API Overview

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/auth/signup` | — | Register new member |
| POST | `/auth/login` | — | Login, get JWT |
| GET | `/auth/me` | Member | Current user info |
| POST | `/auth/forgot` | — | Request password reset |
| GET | `/profile` | Member | Get profile |
| PUT | `/profile` | Member | Update profile + recompute targets |
| GET | `/foods?query=` | Member | Search food items |
| GET | `/targets` | Member | Get calorie/macro targets |
| GET | `/meals?date=` | Member | Get meal logs by date |
| POST | `/meals` | Member | Log a meal |
| DELETE | `/meals/{id}` | Member | Delete a meal log |
| GET | `/notes` | Member | Get diet notes |
| POST | `/notes` | Member | Create diet note |
| PUT | `/notes/{id}` | Member | Update diet note |
| POST | `/diet/plan/generate` | Member | AI-generate 7-day diet plan |
| GET | `/diet/plan` | Member | Get latest diet plan |
| PUT | `/diet/plan` | Member | Update/lock diet plan |
| GET | `/membership` | Member | Get membership status |
| POST | `/membership/upgrade` | Member | Start payment checkout |
| POST | `/membership/cancel` | Member | Cancel membership |
| POST | `/payments/webhook` | — | Stripe webhook handler |
| POST | `/chat/message` | Member | Chat with AI coach |
| GET | `/admin/members` | Admin | List all members |
| GET | `/admin/member/{id}` | Admin | Member detail |
| GET | `/admin/analytics/summary` | Admin | Dashboard stats |
| GET | `/admin/plans` | Admin | List plans |
| POST | `/admin/plans` | Admin | Create plan |
| PUT | `/admin/plans/{id}` | Admin | Update plan |
| GET | `/admin/offers` | Admin | List offers |
| POST | `/admin/offers` | Admin | Create offer |
| PUT | `/admin/offers/{id}` | Admin | Update offer |

---

## Calorie Engine

Uses **Mifflin-St Jeor BMR** formula:
- Male: `(10 × weight_kg) + (6.25 × height_cm) − (5 × age) + 5`
- Female: `(10 × weight_kg) + (6.25 × height_cm) − (5 × age) − 161`

TDEE = BMR × activity multiplier (sedentary=1.2, light=1.375, moderate=1.55, very_active=1.725)

Goal adjustments: loss=−15%, gain=+10%, maintain=0%

---

## Azure OpenAI Setup

1. Create an Azure OpenAI resource in the Azure Portal
2. Deploy a `gpt-4o` model
3. Copy the endpoint and API key into `.env`
4. The chat endpoint and diet plan generator will use it automatically

Without credentials, the API returns a dev-mode placeholder message — all other features work normally.

---

## Production (PostgreSQL + Docker)

```bash
# Update .env
DATABASE_URL=postgresql+asyncpg://gymuser:gympass@db:5432/gymgenai

# From infra/docker/
docker-compose up --build
```

Run migrations inside the container:
```bash
docker exec -it <backend_container> alembic upgrade head
```

---

## Payment Setup (Stripe)

1. Set `PAYMENT_PROVIDER=stripe` in `.env`
2. Add `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`
3. Use Stripe CLI to forward webhooks locally:
   ```bash
   stripe listen --forward-to localhost:8000/payments/webhook
   ```

---

## Postman Collection

Import `docs/postman/GymGenAI.postman_collection.json` into Postman.

The Login/Signup requests auto-save the JWT token to `{{token}}` collection variable.
All authenticated requests use `Bearer {{token}}` automatically.

<!-- Login credentials:

Member: member@gymgenai.com / Member@1234

Admin: admin@gymgenai.com / Admin@1234 -->

<!-- cd C:\Users\amgalav\Downloads\GENAI\GymTrainer\backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000 -->

 <!-- cmd /c "venv\Scripts\uvicorn.exe app.main:app --reload --port 8000" -->