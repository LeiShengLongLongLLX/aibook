from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.domain.states import OCCUPYING
from app.models import Booking


def list_user_bookings(db: Session, user_id: int) -> list[Booking]:
    stmt = (
        select(Booking)
        .options(joinedload(Booking.room), joinedload(Booking.user))
        .where(Booking.user_id == user_id)
        .order_by(Booking.start_at.desc())
    )
    return list(db.scalars(stmt).unique().all())


def get_booking(db: Session, booking_id: int) -> Booking | None:
    stmt = (
        select(Booking)
        .options(joinedload(Booking.room), joinedload(Booking.user))
        .where(Booking.id == booking_id)
    )
    return db.scalars(stmt).unique().first()


def get_by_idempotency(db: Session, key: str) -> Booking | None:
    stmt = (
        select(Booking)
        .options(joinedload(Booking.room), joinedload(Booking.user))
        .where(Booking.idempotency_key == key)
    )
    return db.scalars(stmt).unique().first()


def list_confirmed_in_range(
    db: Session,
    *,
    room_id: int | None,
    start_at: datetime,
    end_at: datetime,
) -> list[Booking]:
    stmt = (
        select(Booking)
        .options(joinedload(Booking.room), joinedload(Booking.user))
        .where(
            Booking.status.in_(OCCUPYING),
            Booking.start_at < end_at,
            Booking.end_at > start_at,
        )
    )
    if room_id is not None:
        stmt = stmt.where(Booking.room_id == room_id)
    return list(db.scalars(stmt).unique().all())


def count_for_room(db: Session, room_id: int) -> int:
    stmt = select(func.count()).select_from(Booking).where(Booking.room_id == room_id)
    return int(db.scalar(stmt) or 0)


def has_overlap(
    db: Session,
    room_id: int,
    start_at: datetime,
    end_at: datetime,
    ignore_id: int | None = None,
) -> bool:
    stmt = select(Booking.id).where(
        Booking.room_id == room_id,
        Booking.status.in_(OCCUPYING),
        Booking.start_at < end_at,
        Booking.end_at > start_at,
    )
    if ignore_id is not None:
        stmt = stmt.where(Booking.id != ignore_id)
    return db.scalar(stmt) is not None


def create_booking(db: Session, booking: Booking) -> Booking:
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return get_booking(db, booking.id) or booking


def save_booking(db: Session, booking: Booking) -> Booking:
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return get_booking(db, booking.id) or booking
