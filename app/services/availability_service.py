from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.domain import rules
from app.repositories import booking_repo, room_repo
from app.schemas import SlotOut

TZ = ZoneInfo(rules.TZ_NAME)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def validate_window(start_at: datetime, end_at: datetime) -> str | None:
    start_at = _ensure_aware(start_at)
    end_at = _ensure_aware(end_at)
    now = datetime.now(TZ)
    if end_at <= start_at:
        return "结束时间必须晚于开始时间"
    duration = int((end_at - start_at).total_seconds() // 60)
    if duration < rules.MIN_DURATION_MINUTES or duration > rules.MAX_DURATION_MINUTES:
        return f"时长需在 {rules.MIN_DURATION_MINUTES}~{rules.MAX_DURATION_MINUTES} 分钟"
    if duration % rules.STEP_MINUTES != 0:
        return f"时长需按 {rules.STEP_MINUTES} 分钟步进"
    if start_at < now + timedelta(minutes=rules.MIN_NOTICE_MINUTES):
        return f"至少提前 {rules.MIN_NOTICE_MINUTES} 分钟预约"
    if start_at.date() > (now + timedelta(days=rules.MAX_ADVANCE_DAYS)).date():
        return f"最多提前 {rules.MAX_ADVANCE_DAYS} 天预约"
    if start_at.weekday() >= 5:
        return "仅支持工作日预约"
    if start_at.time() < rules.OPEN_TIME or end_at.time() > rules.CLOSE_TIME:
        return "预约须在 08:00–21:00 内"
    return None


def search_slots(
    db: Session,
    *,
    date_str: str,
    start_time: str,
    duration_min: int,
    people: int,
    need_projector: bool = False,
    limit: int = 3,
) -> list[SlotOut]:
    start_at = datetime.fromisoformat(f"{date_str}T{start_time}:00").replace(tzinfo=TZ)
    end_at = start_at + timedelta(minutes=duration_min)
    err = validate_window(start_at, end_at)
    if err:
        raise ValueError(err)

    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    rooms = room_repo.list_rooms(db, min_capacity=people, need_projector=need_projector or None)
    results: list[SlotOut] = []
    for room in rooms:
        if booking_repo.has_overlap(db, room.id, start_at, occupy_end):
            continue
        score = 100.0
        reasons = [f"可容纳 {room.capacity} 人"]
        if need_projector and room.has_projector:
            score += 15
            reasons.append("有投影")
        # Prefer closer capacity fit
        score -= max(0, room.capacity - people) * 0.5
        if room.has_video:
            reasons.append("支持视频会议")
        results.append(
            SlotOut(
                room_id=room.id,
                room_name=room.name,
                capacity=room.capacity,
                building=room.building,
                floor=room.floor,
                has_projector=room.has_projector,
                start_at=start_at,
                end_at=end_at,
                score=score,
                reason="，".join(reasons),
            )
        )
    results.sort(key=lambda x: x.score, reverse=True)
    return results[:limit]
