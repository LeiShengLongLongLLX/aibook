from pathlib import Path

from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.api import admin, admin_users, auth, bookings, chat, rooms
from app.api.deps import get_current_user
from app.config import get_settings
from app.db import get_db
from app.repositories import user_repo
from app.schemas import ProfileUpdate, UserOut
from app.seed import seed
from app.services.profile import avatar_file, save_avatar, to_user_out

settings = get_settings()
app = FastAPI(title="AIBook Demo", version="0.1.0")

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(bookings.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(admin_users.router)


@app.get("/api/me", response_model=UserOut)
def api_me(user=Depends(get_current_user)) -> UserOut:
    return to_user_out(user)


@app.patch("/api/me", response_model=UserOut)
def update_me(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> UserOut:
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.department is not None:
        user.department = payload.department
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.email is not None:
        user.email = payload.email
    return to_user_out(user_repo.save_user(db, user))


@app.post("/api/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> UserOut:
    user.avatar_path = await save_avatar(user, file)
    return to_user_out(user_repo.save_user(db, user))


@app.get("/api/avatars/{filename}")
def get_avatar(filename: str) -> FileResponse:
    return FileResponse(avatar_file(filename))


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "llm_enabled": bool(settings.llm_base_url and settings.llm_api_key)}


@app.on_event("startup")
def on_startup() -> None:
    seed()


static_dir = Path(__file__).resolve().parent.parent / "web" / "dist"
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str) -> FileResponse:
        candidate = static_dir / full_path
        if full_path.startswith("api"):
            from fastapi import HTTPException

            raise HTTPException(status_code=404)
        if candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(static_dir / "index.html")
