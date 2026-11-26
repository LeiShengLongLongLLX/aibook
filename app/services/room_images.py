from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import get_settings
from app.models import Room
from app.schemas import RoomOut

MAX_ROOM_IMAGE_BYTES = 5 * 1024 * 1024


def to_room_out(room: Room) -> RoomOut:
    out = RoomOut.model_validate(room)
    if room.image_path:
        out.image_url = f"/api/room-images/{room.image_path}"
    return out


def room_image_dir() -> Path:
    path = Path(get_settings().room_image_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def room_image_file(filename: str) -> Path:
    name = Path(filename).name
    if not name or name != filename or name.startswith("."):
        raise HTTPException(status_code=404, detail="会议室图片不存在")
    path = room_image_dir() / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="会议室图片不存在")
    return path


async def save_room_image(room: Room, upload: UploadFile) -> str:
    data = await upload.read()
    if len(data) > MAX_ROOM_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="会议室图片不能超过 5MB")
    suffix = _image_suffix(data)
    if not suffix:
        raise HTTPException(status_code=400, detail="请上传 jpg、png、gif 或 webp 图片")
    directory = room_image_dir()
    filename = f"{uuid.uuid4().hex}{suffix}"
    target = directory / filename
    target.write_bytes(data)
    if room.image_path:
        old = directory / Path(room.image_path).name
        if old.is_file() and old != target:
            old.unlink()
    return filename


def delete_room_image_file(room: Room) -> None:
    if not room.image_path:
        return
    path = room_image_dir() / Path(room.image_path).name
    if path.is_file():
        path.unlink()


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
