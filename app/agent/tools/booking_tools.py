from sqlalchemy.orm import Session

from app.schemas import SlotOut
from app.services.availability_service import search_slots


def tool_search_rooms(
    db: Session,
    *,
    date: str,
    start_time: str,
    duration_min: int,
    people: int,
    need_projector: bool = False,
    need_video: bool = False,
    need_microphone: bool = False,
    campus: str | None = None,
    limit: int = 3,
    prefer_fit: bool = True,
) -> list[SlotOut]:
    """Agent 唯一查房入口：内部转调 services，不直接写库。"""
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
        limit=limit,
        prefer_fit=prefer_fit,
    )
