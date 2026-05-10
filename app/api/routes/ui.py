from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request
from starlette.responses import RedirectResponse
import os

router = APIRouter(prefix="/ui", tags=["ui"])

_templates_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..", "templates")
templates = Jinja2Templates(directory=_templates_dir)


def page(name: str, request: Request, **ctx):
    return templates.TemplateResponse(f"{name}.html", {"request": request, **ctx})


@router.get("/login", response_class=HTMLResponse)
async def login(request: Request):
    return page("login", request)


@router.get("/signup", response_class=HTMLResponse)
async def signup(request: Request):
    return page("signup", request)


@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password(request: Request):
    return page("forgot_password", request)


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return page("dashboard", request)


@router.get("/meals", response_class=HTMLResponse)
async def meals(request: Request):
    return page("meals", request)


@router.get("/diet-plan", response_class=HTMLResponse)
async def diet_plan(request: Request):
    return page("diet_plan", request)


@router.get("/notes", response_class=HTMLResponse)
async def notes(request: Request):
    return page("notes", request)


@router.get("/chat", response_class=HTMLResponse)
async def chat(request: Request):
    return page("chat", request)


@router.get("/profile", response_class=HTMLResponse)
async def profile(request: Request):
    return page("profile", request)


@router.get("/membership", response_class=HTMLResponse)
async def membership(request: Request):
    return page("membership", request)


@router.get("/video-guide", response_class=HTMLResponse)
async def video_guide(request: Request):
    return page("video_guide", request)


@router.get("/exercises", response_class=HTMLResponse)
async def exercises(request: Request):
    return page("exercises", request)


@router.get("/admin", response_class=HTMLResponse)
async def admin(request: Request):
    return page("admin", request)


@router.get("", response_class=HTMLResponse)
async def ui_root(request: Request):
    return RedirectResponse(url="/ui/login")
