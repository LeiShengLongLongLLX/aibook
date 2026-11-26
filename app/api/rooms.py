from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.repositories import room_repo
from app.schemas import RoomOut, SlotOut
from app.services.availability_service import search_slots
from app.services.room_images import room_image_file, to_room_out

router = APIRouter(prefix="/api", tags=["rooms"])


@router.get("/room-images/{filename}")
def get_room_image(filename: str) -> FileResponse:
    return FileResponse(room_image_file(filename))


@router.get("/rooms", response_model=list[RoomOut])
def list_rooms(
    min_capacity: int | None = Query(default=None),
    need_projector: bool | None = Query(default=None),
    need_video: bool | None = Query(default=None),
    need_microphone: bool | None = Query(default=None),
    campus: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> list[RoomOut]:
    rooms = room_repo.list_rooms(
        db,
        min_capacity=min_capacity,
        need_projector=need_projector,
        need_video=need_video,
        need_microphone=need_microphone,
        campus=campus,
    )
    return [to_room_out(r) for r in rooms]


@router.get("/availability", response_model=list[SlotOut])
def availability(
    date: str,
    start_time: str,
    duration_min: int = 60,
    people: int = 1,
    need_projector: bool = False,
    need_video: bool = False,
    need_microphone: bool = False,
    campus: str | None = None,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> list[SlotOut]:
    try:
        return search_slots(
            db,
            date_str=date,
            start_time=start_time,
            duration_min=duration_min,
            people=people,
            need_projector=need_projector,
            need_video=need_video,
            need_microphone=need_microphone,
            campus=campus,
            limit=10,
        )
    except ValueError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=str(exc)) from exc
