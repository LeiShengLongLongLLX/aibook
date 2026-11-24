from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.equipment import has_equipment
from app.models import Room


def list_rooms(
    db: Session,
    *,
    min_capacity: int | None = None,
    need_projector: bool | None = None,
    need_video: bool | None = None,
    need_microphone: bool | None = None,
    campus: str | None = None,
    active_only: bool = True,
) -> list[Room]:
    stmt = select(Room)
    if active_only:
        stmt = stmt.where(Room.is_active.is_(True))
    if min_capacity is not None:
        stmt = stmt.where(Room.capacity >= min_capacity)
    if campus:
        stmt = stmt.where(Room.campus == campus)
    rooms = list(db.scalars(stmt.order_by(Room.floor, Room.name)).all())

    # JSON 设备字段在 SQLite 上用内存过滤，房间数很少
    if need_projector:
        rooms = [r for r in rooms if has_equipment(r.equipment, "projector")]
    if need_video:
        rooms = [r for r in rooms if has_equipment(r.equipment, "video")]
    if need_microphone:
        rooms = [r for r in rooms if has_equipment(r.equipment, "microphone")]
    return rooms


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


def delete_room(db: Session, room: Room) -> None:
    db.delete(room)
    db.commit()
