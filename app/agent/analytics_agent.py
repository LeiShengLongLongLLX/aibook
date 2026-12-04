"""Analytics Agent：根据近期预约给出习惯说明和取消风险，不写入预约。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Booking, User
from app.repositories import booking_repo

_WINDOW_DAYS = 30


def recommendation_hint(db: Session, user: User) -> str:
    profile = _profile(db, user.id)
    if profile["total"] == 0:
        return ""
    parts: list[str] = []
    if profile["period"]:
        parts.append(f"你最近的预约多在{profile['period']}")
    if profile["floor"]:
        parts.append(f"常订{profile['floor']}")
    if not parts:
        return ""
    return "补充：" + "，".join(parts) + "。"


def answer_profile(db: Session, user: User) -> str:
    profile = _profile(db, user.id)
    if profile["total"] == 0:
        return "你还没有预约记录，暂时看不出订房习惯，也没有取消风险。"
    lines = [
        f"近 {_WINDOW_DAYS} 天你有 {profile['total']} 条预约，其中取消 {profile['cancel_count']} 条。",
    ]
    if profile["period"]:
        lines.append(f"已确认的预约多在{profile['period']}。")
    if profile["floor"]:
        lines.append(f"最常订的是{profile['floor']}。")
    lines.append(f"取消风险：{profile['level']}。{profile['note']}")
    lines.append("当前没有签到数据，不能把未到场记成爽约；这里只按取消次数提示，不会自动禁止预约。")
    return "\n".join(lines)


def risk_rows(db: Session) -> list[dict]:
    since = _since()
    bookings = [
        item
        for item in db.scalars(select(Booking).options(joinedload(Booking.user))).unique().all()
        if _aware(item.created_at) >= since
    ]
    grouped: dict[int, list[Booking]] = {}
    for booking in bookings:
        grouped.setdefault(booking.user_id, []).append(booking)
    rows = []
    for items in grouped.values():
        user = items[0].user
        if user is None:
            continue
        cancel_count = sum(1 for item in items if item.status == "cancelled")
        level, note = _risk(cancel_count)
        if level == "低":
            continue
        rows.append(
            {
                "employee_no": user.employee_no,
                "user_name": user.name,
                "cancel_count": cancel_count,
                "level": level,
                "note": note,
            }
        )
    rows.sort(key=lambda item: item["cancel_count"], reverse=True)
    return rows


def _profile(db: Session, user_id: int) -> dict:
    since = _since()
    bookings = [
        item
        for item in booking_repo.list_user_bookings(db, user_id)
        if _aware(item.created_at) >= since
    ]
    confirmed = [item for item in bookings if item.status == "confirmed"]
    cancel_count = sum(1 for item in bookings if item.status == "cancelled")
    hours = [_aware(item.start_at).hour for item in confirmed]
    afternoon = sum(1 for hour in hours if hour >= 12)
    morning = len(hours) - afternoon
    period = ""
    if hours:
        period = "下午" if afternoon >= morning else "上午"
    floors: dict[str, int] = {}
    for item in confirmed:
        floor = getattr(item.room, "floor", "") or ""
        if floor:
            floors[floor] = floors.get(floor, 0) + 1
    floor = max(floors, key=floors.get) if floors else ""
    level, note = _risk(cancel_count)
    return {
        "total": len(bookings),
        "cancel_count": cancel_count,
        "period": period,
        "floor": floor,
        "level": level,
        "note": note,
    }


def _risk(cancel_count: int) -> tuple[str, str]:
    if cancel_count >= 3:
        return "高", "近 30 天取消达到 3 次。订房间前建议和管理员确认，系统不会因此自动禁订。"
    if cancel_count >= 1:
        return "中", "近 30 天有取消记录，暂时只作提示。"
    return "低", "近 30 天没有取消记录。"


def _since() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=_WINDOW_DAYS)


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
