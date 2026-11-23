from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db import get_db
from app.models import Room
from app.repositories import room_repo
from app.schemas import CalendarBlock, RoomCreate, RoomOut, RoomUpdate
from app.services.booking_service import calendar_for_date

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/rooms", response_model=list[RoomOut])
def admin_rooms(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> list[RoomOut]:
    return [RoomOut.model_validate(r) for r in room_repo.list_rooms(db, active_only=False)]


@router.post("/rooms", response_model=RoomOut, status_code=201)
def create_room(
    payload: RoomCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> RoomOut:
    if room_repo.get_by_name(db, payload.name):
        raise HTTPException(status_code=400, detail="会议室名称已存在")
    data = payload.model_dump()
    room = Room(**data)
    return RoomOut.model_validate(room_repo.create_room(db, room))


@router.patch("/rooms/{room_id}", response_model=RoomOut)
def update_room(
    room_id: int,
    payload: RoomUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> RoomOut:
    room = room_repo.get_room(db, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="会议室不存在")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(room, key, value)
    return RoomOut.model_validate(room_repo.save_room(db, room))


@router.get("/calendar", response_model=list[CalendarBlock])
def calendar(
    date: str = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> list[CalendarBlock]:
    return calendar_for_date(db, date)
