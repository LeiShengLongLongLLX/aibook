from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.domain import rules
from app.domain.equipment import equipment_labels, has_equipment, normalize_equipment
from app.repositories import booking_repo, room_repo
from app.schemas import EquipmentConfig, SlotOut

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
    need_video: bool = False,
    need_microphone: bool = False,
    campus: str | None = None,
    limit: int = 3,
    prefer_fit: bool = True,
) -> list[SlotOut]:
    start_at = datetime.fromisoformat(f"{date_str}T{start_time}:00").replace(tzinfo=TZ)
    end_at = start_at + timedelta(minutes=duration_min)
    err = validate_window(start_at, end_at)
    if err:
        raise ValueError(err)

    occupy_end = end_at + timedelta(minutes=rules.BUFFER_MINUTES)
    rooms = room_repo.list_rooms(
        db,
        min_capacity=people,
        need_projector=need_projector or None,
        need_video=need_video or None,
        need_microphone=need_microphone or None,
        campus=campus,
    )
    results: list[SlotOut] = []
    for room in rooms:
        if booking_repo.has_overlap(db, room.id, start_at, occupy_end):
            continue
        eq = normalize_equipment(room.equipment)
        score = 100.0
        reasons = [f"可容纳 {room.capacity} 人", room.campus]
        if need_projector and has_equipment(eq, "projector"):
            score += 15
        if need_video and has_equipment(eq, "video"):
            score += 10
        if need_microphone and has_equipment(eq, "microphone"):
            score += 8
        labels = equipment_labels(eq)
        if labels:
            reasons.append("设备：" + "、".join(labels))
        if prefer_fit:
            score -= max(0, room.capacity - people) * 0.5
        results.append(
            SlotOut(
                room_id=room.id,
                room_name=room.name,
                capacity=room.capacity,
                campus=room.campus,
                building=room.building,
                floor=room.floor,
                address=room.address or "",
                equipment=EquipmentConfig(**eq),
                start_at=start_at,
                end_at=end_at,
                score=score,
                reason="，".join(reasons),
            )
        )
    results.sort(key=lambda x: x.score, reverse=True)
    return results[:limit]
