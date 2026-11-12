from sqlalchemy.orm import Session

from app.services.availability_service import search_slots
from app.schemas import SlotOut


def tool_search_rooms(
    db: Session,
    *,
    date: str,
    start_time: str,
    duration_min: int,
    people: int,
    need_projector: bool = False,
) -> list[SlotOut]:
    """Agent 唯一查房入口：内部转调 services，不直接写库。"""
    return search_slots(
        db,
        date_str=date,
        start_time=start_time,
        duration_min=duration_min,
        people=people,
        need_projector=need_projector,
    )
