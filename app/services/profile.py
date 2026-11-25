from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import get_settings
from app.models import User
from app.schemas import UserOut

MAX_AVATAR_BYTES = 2 * 1024 * 1024


def to_user_out(user: User) -> UserOut:
    out = UserOut.model_validate(user)
    if user.avatar_path:
        out.avatar_url = f"/api/avatars/{user.avatar_path}"
    return out


def avatar_dir() -> Path:
    path = Path(get_settings().avatar_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def avatar_file(filename: str) -> Path:
    name = Path(filename).name
    if not name or name != filename or name.startswith("."):
        raise HTTPException(status_code=404, detail="头像不存在")
    path = avatar_dir() / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="头像不存在")
    return path


async def save_avatar(user: User, upload: UploadFile) -> str:
    data = await upload.read()
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="头像不能超过 2MB")
    suffix = _image_suffix(data)
    if not suffix:
        raise HTTPException(status_code=400, detail="请上传 jpg、png、gif 或 webp 图片")
    directory = avatar_dir()
    filename = f"{uuid.uuid4().hex}{suffix}"
    target = directory / filename
    target.write_bytes(data)
    if user.avatar_path:
        old = directory / Path(user.avatar_path).name
        if old.is_file() and old != target:
            old.unlink()
    return filename


def _image_suffix(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return ".webp"
    return None
