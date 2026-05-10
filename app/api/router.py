from fastapi import APIRouter
from app.api.routes import auth, profile, nutrition, membership, chat, admin, ui

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(nutrition.router)
api_router.include_router(membership.router)
api_router.include_router(chat.router)
api_router.include_router(admin.router)
api_router.include_router(ui.router)
