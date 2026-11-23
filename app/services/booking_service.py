from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain import rules
from app.domain.states import BookingStatus
from app.models import Booking, User
from app.repositories import booking_repo, room_repo
from app.schemas import BookingCreate, BookingOut, CalendarBlock
from app.services.availability_service import TZ, validate_window, _ensure_aware


class BookingConflictError(Exception):
    def __init__(self, message: str = "该时段已被占用"):
        self.message = message
        super().__init__(message)


def to_booking_out(booking: Booking) -> BookingOut:
    return BookingOut(
        id=booking.id,
        room_id=booking.room_id,
        room_name=booking.room.name if booking.room else "",
        user_id=booking.user_id,
        user_name=booking.user.name if booking.user else "",
        title=booking.title,
        people=booking.people,
        start_at=_ensure_aware(booking.start_at),
        end_at=_ensure_aware(booking.end_at),
        status=booking.status,
        source=booking.source,
    )


def create_booking(
    db: Session,
    user: User,
    payload: BookingCreate,
    *,
    idempotency_key: str | None = None,
) -> BookingOut:
    if idempotency_key:
        existing = booking_repo.get_by_idempotency(db, idempotency_key)
        if existing:
            return to_booking_out(existing)

    start_at = _ensure_aware(payload.start_at)
    end_at = _ensure_aware(payload.end_at)
    err = validate_window(start_at, end_at)
    if err:
        raise ValueError(err)

    room = room_repo.get_room(db, payload.room_id)
    if not room or not room.is_active:
        raise ValueError("会议室不存在或已停用")
    if payload.people > room.capacity:
        raise ValueError(f"人数超过会议室容量（{room.capacity}）")

    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    if booking_repo.has_overlap(db, room.id, start_at, occupy_end):
        raise BookingConflictError("该时段已被占用，请换房间或换时间")

    booking = Booking(
        room_id=room.id,
        user_id=user.id,
        title=payload.title or "会议",
        people=payload.people,
        start_at=start_at,
        end_at=end_at,
        status=BookingStatus.CONFIRMED.value,
        source=payload.source,
        idempotency_key=idempotency_key,
    )
    try:
        saved = booking_repo.create_booking(db, booking)
    except IntegrityError as exc:
        db.rollback()
        raise BookingConflictError("该时段已被占用，请换房间或换时间") from exc
    return to_booking_out(saved)


def list_my_bookings(db: Session, user_id: int) -> list[BookingOut]:
    return [to_booking_out(b) for b in booking_repo.list_user_bookings(db, user_id)]


def cancel_booking(db: Session, user: User, booking_id: int) -> BookingOut:
    booking = booking_repo.get_booking(db, booking_id)
    if not booking:
        raise ValueError("预约不存在")
    if booking.user_id != user.id and user.role != "admin":
        raise PermissionError("只能取消自己的预约")
    if booking.status != BookingStatus.CONFIRMED.value:
        raise ValueError("当前状态不可取消")
    booking.status = BookingStatus.CANCELLED.value
    return to_booking_out(booking_repo.save_booking(db, booking))


def calendar_for_date(db: Session, date_str: str) -> list[CalendarBlock]:
    day = datetime.fromisoformat(f"{date_str}T00:00:00").replace(tzinfo=TZ)
    end = day + timedelta(days=1)
    bookings = booking_repo.list_confirmed_in_range(db, room_id=None, start_at=day, end_at=end)
    return [
        CalendarBlock(
            room_id=b.room_id,
            room_name=b.room.name if b.room else "",
            booking_id=b.id,
            title=b.title,
            start_at=_ensure_aware(b.start_at),
            end_at=_ensure_aware(b.end_at),
            status=b.status,
        )
        for b in bookings
    ]
