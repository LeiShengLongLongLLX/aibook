from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db import get_db
from app.models import Room
from app.repositories import booking_repo, room_repo
from app.schemas import (
    CalendarBlock,
    HandoffOut,
    RiskOut,
    RoomCreate,
    RoomDraft,
    RoomImportPreview,
    RoomImportResult,
    NoShowReport,
    RoomOut,
    RoomUpdate,
    UtilizationRow,
    WaitlistOut,
)
from app.services.booking_service import calendar_for_date
from app.services.document_rooms import DocumentParseError, apply_room_drafts, parse_uploaded_file
from app.services.room_images import delete_room_image_file, save_room_image, to_room_out

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/rooms", response_model=list[RoomOut])
def admin_rooms(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> list[RoomOut]:
    return [to_room_out(r) for r in room_repo.list_rooms(db, active_only=False)]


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
    return to_room_out(room_repo.create_room(db, room))


@router.delete("/rooms/{room_id}")
def delete_room(
    room_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> dict:
    room = room_repo.get_room(db, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="会议室不存在")
    if booking_repo.count_for_room(db, room_id):
        raise HTTPException(status_code=400, detail="该会议室已有预约记录，无法删除。可改为停用。")
    delete_room_image_file(room)
    room_repo.delete_room(db, room)
    return {"ok": True}


@router.post("/rooms/import", response_model=RoomImportPreview)
async def import_rooms_preview(
    file: UploadFile = File(...),
    _admin=Depends(require_admin),
) -> RoomImportPreview:
    data = await file.read()
    try:
        rooms = parse_uploaded_file(file.filename or "", data)
    except DocumentParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RoomImportPreview(filename=file.filename or "", rooms=rooms)


@router.post("/rooms/import/apply", response_model=RoomImportResult)
def import_rooms_apply(
    rooms: list[RoomDraft],
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> RoomImportResult:
    if not rooms:
        raise HTTPException(status_code=400, detail="没有可写入的会议室")
    created, updated = apply_room_drafts(db, rooms)
    return RoomImportResult(created=created, updated=updated)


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
    return to_room_out(room_repo.save_room(db, room))


@router.post("/rooms/{room_id}/image", response_model=RoomOut)
async def upload_room_image(
    room_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> RoomOut:
    room = room_repo.get_room(db, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="会议室不存在")
    room.image_path = await save_room_image(room, file)
    return to_room_out(room_repo.save_room(db, room))


@router.delete("/rooms/{room_id}/image", response_model=RoomOut)
def remove_room_image(
    room_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> RoomOut:
    room = room_repo.get_room(db, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="会议室不存在")
    delete_room_image_file(room)
    room.image_path = None
    return to_room_out(room_repo.save_room(db, room))


@router.get("/calendar", response_model=list[CalendarBlock])
def calendar(
    date: str = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> list[CalendarBlock]:
    return calendar_for_date(db, date)


@router.get("/utilization", response_model=list[UtilizationRow])
def room_utilization(
    date: str = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> list[UtilizationRow]:
    from app.services.room_ops import utilization

    return [UtilizationRow.model_validate(item) for item in utilization(db, date)]


@router.get("/waitlist", response_model=list[WaitlistOut])
def admin_waitlist(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> list[WaitlistOut]:
    from app.services.room_ops import list_waitlist, to_waitlist_out

    return [to_waitlist_out(item) for item in list_waitlist(db)]


@router.get("/no-show", response_model=NoShowReport)
def room_no_show(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> NoShowReport:
    from app.services.room_ops import no_show_report

    return NoShowReport.model_validate(no_show_report(db, days))


@router.post("/no-show/release")
def release_overdue(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> dict:
    from app.services.room_ops import release_no_shows

    return {"released": release_no_shows(db)}


@router.get("/handoffs", response_model=list[HandoffOut])
def handoffs(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> list[HandoffOut]:
    from app.agent.handoff import list_handoffs

    return [HandoffOut.model_validate(item) for item in list_handoffs(db)]


@router.post("/handoffs/{ticket_id}/close", response_model=HandoffOut)
def close_handoff_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> HandoffOut:
    from app.agent.handoff import close_handoff

    ticket = close_handoff(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="转人工记录不存在")
    return HandoffOut.model_validate(ticket)


@router.get("/analytics/risks", response_model=list[RiskOut])
def analytics_risks(db: Session = Depends(get_db), _admin=Depends(require_admin)) -> list[RiskOut]:
    from app.agent.analytics_agent import risk_rows

    return [RiskOut.model_validate(item) for item in risk_rows(db)]
