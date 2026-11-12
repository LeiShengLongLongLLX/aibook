from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Room


def list_rooms(
    db: Session,
    *,
    min_capacity: int | None = None,
    need_projector: bool | None = None,
    active_only: bool = True,
) -> list[Room]:
    stmt = select(Room)
    if active_only:
        stmt = stmt.where(Room.is_active.is_(True))
    if min_capacity is not None:
        stmt = stmt.where(Room.capacity >= min_capacity)
    if need_projector:
        stmt = stmt.where(Room.has_projector.is_(True))
    return list(db.scalars(stmt.order_by(Room.name)).all())


def get_room(db: Session, room_id: int) -> Room | None:
    return db.get(Room, room_id)


def get_by_name(db: Session, name: str) -> Room | None:
    return db.scalar(select(Room).where(Room.name == name))


def create_room(db: Session, room: Room) -> Room:
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


def save_room(db: Session, room: Room) -> Room:
    db.add(room)
    db.commit()
    db.refresh(room)
    return room
