"""改期、签到、爽约释放、候补、利用率和爽约率。"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.domain import rules
from app.domain.states import BookingStatus, OCCUPYING
from app.models import Booking, User, WaitlistEntry
from app.repositories import booking_repo, room_repo
from app.schemas import BookingOut, WaitlistOut
from app.services.availability_service import TZ, _ensure_aware, validate_window
from app.services.booking_service import BookingConflictError, to_booking_out

WAITING = "waiting"
OFFERED = "offered"
BOOKED = "booked"
EXPIRED = "expired"
CANCELLED = "cancelled"


def reschedule_booking(db: Session, user: User, booking_id: int, start_at: datetime, end_at: datetime) -> BookingOut:
    booking = booking_repo.get_booking(db, booking_id)
    if not booking:
        raise ValueError("预约不存在")
    if booking.user_id != user.id and user.role != "admin":
        raise PermissionError("只能改期自己的预约")
    if booking.status != BookingStatus.CONFIRMED.value:
        raise ValueError("只有未签到的预约可以改期")
    start_at = _ensure_aware(start_at)
    end_at = _ensure_aware(end_at)
    err = validate_window(start_at, end_at)
    if err:
        raise ValueError(err)
    if _ensure_aware(booking.start_at) <= datetime.now(TZ):
        raise ValueError("会议已经开始，不能改期")
    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    if booking_repo.has_overlap(db, booking.room_id, start_at, occupy_end, ignore_id=booking.id):
        raise BookingConflictError("新时段已被占用")
    booking.start_at = start_at
    booking.end_at = end_at
    try:
        saved = booking_repo.save_booking(db, booking)
    except IntegrityError as exc:
        db.rollback()
        raise BookingConflictError("新时段已被占用") from exc
    return to_booking_out(saved)


def check_in(db: Session, user: User, booking_id: int) -> BookingOut:
    booking = booking_repo.get_booking(db, booking_id)
    if not booking:
        raise ValueError("预约不存在")
    if booking.user_id != user.id and user.role != "admin":
        raise PermissionError("只能为自己的预约签到")
    if booking.status != BookingStatus.CONFIRMED.value:
        raise ValueError("当前状态不能签到")
    start_at = _ensure_aware(booking.start_at)
    now = datetime.now(TZ)
    open_at = start_at - timedelta(minutes=rules.CHECKIN_BEFORE_MINUTES)
    close_at = start_at + timedelta(minutes=rules.CHECKIN_AFTER_MINUTES)
    if now < open_at or now > close_at:
        raise ValueError("签到时间是开始前 15 分钟到开始后 15 分钟")
    booking.status = BookingStatus.CHECKED_IN.value
    return to_booking_out(booking_repo.save_booking(db, booking))


def release_no_shows(db: Session) -> int:
    """开始 15 分钟后仍未签到的预约记为爽约，并把房间让给候补队首。"""
    now = datetime.now(TZ)
    deadline = now - timedelta(minutes=rules.CHECKIN_AFTER_MINUTES)
    earliest = now - timedelta(hours=24)
    _expire_offers(db, now)
    overdue = list(
        db.scalars(
            select(Booking)
            .options(joinedload(Booking.room), joinedload(Booking.user))
            .where(
                Booking.status == BookingStatus.CONFIRMED.value,
                Booking.start_at <= deadline,
                Booking.start_at >= earliest,
            )
        ).unique().all()
    )
    released = 0
    for booking in overdue:
        booking.status = BookingStatus.NO_SHOW.value
        _offer_next(db, booking, now)
        released += 1
    if released:
        db.commit()
    else:
        db.commit()
    return released


def join_waitlist(
    db: Session,
    user: User,
    *,
    room_id: int,
    start_at: datetime,
    end_at: datetime,
    people: int,
) -> WaitlistEntry:
    room = room_repo.get_room(db, room_id)
    if not room or not room.is_active:
        raise ValueError("会议室不存在或已停用")
    start_at = _ensure_aware(start_at)
    end_at = _ensure_aware(end_at)
    err = validate_window(start_at, end_at)
    if err:
        raise ValueError(err)
    if people > room.capacity:
        raise ValueError(f"人数超过会议室容量（{room.capacity}）")
    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    if not booking_repo.has_overlap(db, room.id, start_at, occupy_end):
        raise ValueError("这个时段还有空，可以直接预约，不必候补")
    queued = _queue_for_slot(db, room.id, start_at, end_at)
    if len(queued) >= rules.WAITLIST_LIMIT:
        raise ValueError(f"同一时段最多候补 {rules.WAITLIST_LIMIT} 人")
    if any(item.user_id == user.id for item in queued):
        raise ValueError("你已经在这个时段排队")
    entry = WaitlistEntry(
        room_id=room.id,
        user_id=user.id,
        people=people,
        start_at=start_at,
        end_at=end_at,
        status=WAITING,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def confirm_waitlist(db: Session, user: User, entry_id: int) -> BookingOut:
    entry = _get_entry(db, entry_id)
    if entry is None:
        raise ValueError("候补不存在")
    if entry.user_id != user.id and user.role != "admin":
        raise PermissionError("只能确认自己的候补")
    now = datetime.now(TZ)
    if entry.status != OFFERED or entry.offer_expires_at is None or _ensure_aware(entry.offer_expires_at) < now:
        raise ValueError("候补还没有轮到你，或确认时间已过")
    start_at = _ensure_aware(entry.start_at)
    end_at = _ensure_aware(entry.end_at)
    now = datetime.now(TZ)
    if start_at < now:
        start_at = now
    if end_at <= start_at:
        raise ValueError("这个时段已经结束")
    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    if booking_repo.has_overlap(db, entry.room_id, start_at, occupy_end):
        raise BookingConflictError("房间又被占用了，请继续等待")
    booking = Booking(
        room_id=entry.room_id,
        user_id=entry.user_id,
        title="候补会议",
        people=entry.people,
        start_at=start_at,
        end_at=end_at,
        status=BookingStatus.CONFIRMED.value,
        source="waitlist",
    )
    entry.status = BOOKED
    try:
        saved = booking_repo.create_booking(db, booking)
    except IntegrityError as exc:
        db.rollback()
        raise BookingConflictError("房间又被占用了，请继续等待") from exc
    db.add(entry)
    db.commit()
    return to_booking_out(saved)


def to_waitlist_out(entry: WaitlistEntry) -> WaitlistOut:
    return WaitlistOut(
        id=entry.id,
        room_id=entry.room_id,
        room_name=entry.room.name if entry.room else "",
        user_id=entry.user_id,
        user_name=entry.user.name if entry.user else "",
        people=entry.people,
        start_at=_ensure_aware(entry.start_at),
        end_at=_ensure_aware(entry.end_at),
        status=entry.status,
        offer_expires_at=_ensure_aware(entry.offer_expires_at) if entry.offer_expires_at else None,
        created_at=_ensure_aware(entry.created_at),
    )


def list_my_waitlist(db: Session, user_id: int) -> list[WaitlistEntry]:
    stmt = (
        select(WaitlistEntry)
        .options(joinedload(WaitlistEntry.room), joinedload(WaitlistEntry.user))
        .where(WaitlistEntry.user_id == user_id, WaitlistEntry.status.in_([WAITING, OFFERED]))
        .order_by(WaitlistEntry.created_at)
    )
    return list(db.scalars(stmt).unique().all())


def list_waitlist(db: Session) -> list[WaitlistEntry]:
    stmt = (
        select(WaitlistEntry)
        .options(joinedload(WaitlistEntry.room), joinedload(WaitlistEntry.user))
        .where(WaitlistEntry.status.in_([WAITING, OFFERED]))
        .order_by(WaitlistEntry.room_id, WaitlistEntry.created_at)
    )
    return list(db.scalars(stmt).unique().all())


def utilization(db: Session, date_str: str) -> list[dict]:
    day = datetime.fromisoformat(f"{date_str}T00:00:00").replace(tzinfo=TZ)
    open_start = day.replace(hour=rules.OPEN_TIME.hour, minute=rules.OPEN_TIME.minute)
    open_end = day.replace(hour=rules.CLOSE_TIME.hour, minute=rules.CLOSE_TIME.minute)
    open_minutes = int((open_end - open_start).total_seconds() // 60) if day.weekday() < 5 else 0
    bookings = booking_repo.list_confirmed_in_range(db, room_id=None, start_at=open_start, end_at=open_end)
    used: dict[int, int] = {}
    for booking in bookings:
        start = max(_ensure_aware(booking.start_at), open_start)
        end = min(_ensure_aware(booking.end_at), open_end)
        minutes = max(0, int((end - start).total_seconds() // 60))
        used[booking.room_id] = used.get(booking.room_id, 0) + minutes
    rows = []
    for room in room_repo.list_rooms(db, active_only=False):
        booked = used.get(room.id, 0)
        rate = round(booked / open_minutes, 4) if open_minutes else 0
        rows.append(
            {
                "room_id": room.id,
                "room_name": room.name,
                "booked_minutes": booked,
                "open_minutes": open_minutes,
                "rate": rate,
            }
        )
    return rows


def no_show_report(db: Session, days: int = 30) -> dict:
    since = datetime.now(TZ) - timedelta(days=days)
    bookings = list(
        db.scalars(
            select(Booking)
            .options(joinedload(Booking.room))
            .where(Booking.start_at >= since, Booking.start_at <= datetime.now(TZ))
        ).unique().all()
    )
    counted = [item for item in bookings if item.status in {BookingStatus.CHECKED_IN.value, BookingStatus.NO_SHOW.value, BookingStatus.CONFIRMED.value}]
    no_show = [item for item in counted if item.status == BookingStatus.NO_SHOW.value]
    by_room: dict[int, dict] = {}
    for item in counted:
        row = by_room.setdefault(item.room_id, {"room_id": item.room_id, "room_name": item.room.name if item.room else "", "total": 0, "no_show": 0, "rate": 0})
        row["total"] += 1
        if item.status == BookingStatus.NO_SHOW.value:
            row["no_show"] += 1
    rooms = []
    for row in by_room.values():
        row["rate"] = round(row["no_show"] / row["total"], 4) if row["total"] else 0
        rooms.append(row)
    rooms.sort(key=lambda item: item["rate"], reverse=True)
    total = len(counted)
    return {
        "days": days,
        "total": total,
        "no_show": len(no_show),
        "rate": round(len(no_show) / total, 4) if total else 0,
        "rooms": rooms,
    }


def _offer_next(db: Session, booking: Booking, now: datetime) -> None:
    queued = _queue_for_slot(db, booking.room_id, _ensure_aware(booking.start_at), _ensure_aware(booking.end_at))
    waiting = [item for item in queued if item.status == WAITING]
    if not waiting:
        return
    head = waiting[0]
    head.status = OFFERED
    head.offer_expires_at = now + timedelta(minutes=rules.WAITLIST_OFFER_MINUTES)
    db.add(head)


def _expire_offers(db: Session, now: datetime) -> None:
    offered = list(db.scalars(select(WaitlistEntry).where(WaitlistEntry.status == OFFERED)).all())
    for entry in offered:
        if entry.offer_expires_at and _ensure_aware(entry.offer_expires_at) < now:
            entry.status = EXPIRED
            db.add(entry)


def _queue_for_slot(db: Session, room_id: int, start_at: datetime, end_at: datetime) -> list[WaitlistEntry]:
    stmt = (
        select(WaitlistEntry)
        .where(
            WaitlistEntry.room_id == room_id,
            WaitlistEntry.status.in_([WAITING, OFFERED]),
            WaitlistEntry.start_at < end_at,
            WaitlistEntry.end_at > start_at,
        )
        .order_by(WaitlistEntry.created_at)
    )
    return list(db.scalars(stmt).all())


def _get_entry(db: Session, entry_id: int) -> WaitlistEntry | None:
    stmt = select(WaitlistEntry).options(joinedload(WaitlistEntry.room)).where(WaitlistEntry.id == entry_id)
    return db.scalars(stmt).unique().first()
