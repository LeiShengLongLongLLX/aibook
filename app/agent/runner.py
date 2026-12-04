from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.agent.tools.booking_tools import tool_search_rooms
from app.domain import rules
from app.llm_gateway import LLMError, chat_completion, extract_json_object, llm_enabled
from app.models import User
from app.repositories import booking_repo, room_repo
from app.schemas import BookingCreate, BookingOut, SlotOut
from app.services.booking_service import BookingConflictError, create_booking, to_booking_out

TZ = ZoneInfo(rules.TZ_NAME)
SESSION_STATE: dict[str, dict[str, Any]] = {}


def _prompt_text() -> str:
    path = Path(__file__).parent / "prompts" / "booking_v1.txt"
    return path.read_text(encoding="utf-8")


def _today() -> datetime:
    return datetime.now(TZ)


def _get_session(session_id: str) -> dict[str, Any]:
    if session_id not in SESSION_STATE:
        SESSION_STATE[session_id] = {"slots": {}, "rounds": 0}
    return SESSION_STATE[session_id]


def import_session(session_id: str, saved: dict[str, Any] | None) -> None:
    """用已保存的槽位恢复这轮对话，避免重新登录或重启后上下文丢失。"""
    raw = saved or {}
    slots = raw.get("slots") or {}
    offer = raw.get("offer") if isinstance(raw.get("offer"), dict) else None
    SESSION_STATE[session_id] = {
        "slots": dict(slots) if isinstance(slots, dict) else {},
        "rounds": int(raw.get("rounds") or 0),
        "offer": offer,
    }


def export_session(session_id: str) -> dict[str, Any]:
    state = SESSION_STATE.get(session_id) or {}
    slots = state.get("slots") or {}
    offer = state.get("offer") if isinstance(state.get("offer"), dict) else None
    return {
        "slots": dict(slots) if isinstance(slots, dict) else {},
        "rounds": int(state.get("rounds") or 0),
        "offer": offer,
    }


def _merge_slots(dst: dict[str, Any], src: dict[str, Any]) -> dict[str, Any]:
    for key, value in src.items():
        if value is not None and value != "":
            dst[key] = value
    return dst


def _rule_extract(message: str) -> dict[str, Any]:
    text = message.strip()
    slots: dict[str, Any] = {
        "date": None,
        "start_time": None,
        "duration_min": None,
        "people": None,
        "need_projector": None,
        "need_video": None,
        "need_microphone": None,
        "room_name": None,
        "floor": None,
    }
    intent = "other"
    if "取消" in text:
        intent = "cancel"
    elif _is_availability_ask(text):
        intent = "query"
    elif any(k in text for k in ("我的预约", "查一下", "看看预约", "看看我的")):
        intent = "query"
    elif any(k in text for k in ("订一间", "预定", "预订", "会议室", "开会", "帮我约", "帮我订", "想约", "预约一下", "约明天", "约后天", "约今天")):
        intent = "book"
    elif "约" in text and any(k in text for k in ("点", "人", "小时", "下午", "上午")):
        intent = "book"

    now = _today()
    if "后天" in text:
        slots["date"] = (now + timedelta(days=2)).date().isoformat()
    elif "明天" in text:
        slots["date"] = (now + timedelta(days=1)).date().isoformat()
    elif "今天" in text:
        slots["date"] = now.date().isoformat()

    m_date = re.search(r"(\d{1,2})月(\d{1,2})日", text)
    if m_date:
        month, day = int(m_date.group(1)), int(m_date.group(2))
        year = now.year
        slots["date"] = datetime(year, month, day, tzinfo=TZ).date().isoformat()

    if "下午" in text and not re.search(r"\d{1,2}\s*点", text):
        slots["start_time"] = "14:00"
    if "上午" in text and not re.search(r"\d{1,2}\s*点", text):
        slots["start_time"] = "09:30"

    m_hour = re.search(r"(\d{1,2})\s*点\s*(\d{1,2})?", text)
    if m_hour:
        hour = int(m_hour.group(1))
        minute = int(m_hour.group(2) or 0)
        if "下午" in text and hour < 12:
            hour += 12
        if "晚上" in text and hour < 12:
            hour += 12
        slots["start_time"] = f"{hour:02d}:{minute:02d}"

    m_people = re.search(r"(\d{1,3})\s*个?\s*人", text)
    if m_people:
        slots["people"] = int(m_people.group(1))

    slots["floor"] = _floor_code(text)

    if "投影" in text:
        slots["need_projector"] = True
    if any(k in text for k in ("视频会议", "视频", "远程会议", "线上会议")):
        slots["need_video"] = True
    if "话筒" in text or "麦克风" in text:
        slots["need_microphone"] = True

    if "两小时" in text or "2小时" in text or "二小时" in text:
        slots["duration_min"] = 120
    elif "一小时" in text or "1小时" in text or "一个小时" in text:
        slots["duration_min"] = 60
    elif "半小时" in text or "30分钟" in text:
        slots["duration_min"] = 30
    elif "小时" in text:
        slots["duration_min"] = 60

    room_codes = _room_codes(text)
    if len(room_codes) == 1:
        slots["room_name"] = room_codes[0]

    reply = "我来帮你找会议室。"
    return {"intent": intent, "slots": slots, "reply": reply}


def _llm_extract(message: str, provider: str | None = None) -> dict[str, Any]:
    today = _today().date().isoformat()
    system = _prompt_text() + f"\n今天的日期是 {today}。"
    content = chat_completion(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": message},
        ],
        provider=provider,
    )
    data = extract_json_object(content)
    slots = data.get("slots") or {}
    return {
        "intent": data.get("intent") or "other",
        "slots": slots,
        "reply": data.get("reply") or "好的。",
    }


def _room_codes(text: str) -> list[str]:
    """抽出房间号。204-2 这类带横线的号码优先，避免把 204 误当成别的房间。"""
    found = re.findall(r"\d{2,4}-\d+|\d{3,4}", text)
    hyphen = [code for code in found if "-" in code]
    if hyphen:
        return hyphen
    return found


def _is_inventory_ask(text: str) -> bool:
    """问会议室一共有多少、都有哪些，不是在问某个时段的空闲。"""
    if any(k in text for k in ("空闲", "有空", "空着", "明天", "后天", "今天", "下午", "上午", "晚上")):
        return False
    if any(k in text for k in ("多少间", "几间会议室", "多少个会议室", "会议室总数", "一共有多少", "有多少会议室", "所有会议室", "全部会议室")):
        return True
    return any(k in text for k in ("有哪些会议室", "哪些会议室", "有哪些房间", "哪些房间")) and not any(
        k in text for k in ("订", "约", "预定", "预订")
    )


def _inventory_events(db: Session, state: dict[str, Any]) -> list[dict[str, Any]]:
    rooms = room_repo.list_rooms(db)
    if not rooms:
        content = "目前还没有录入会议室。"
    else:
        lines = [f"目前一共有 {len(rooms)} 间会议室："]
        for index, room in enumerate(rooms, start=1):
            place = room.address or f"{room.campus}{room.building}{room.floor}"
            lines.append(f"{index}. {room.name}，容量 {room.capacity} 人，{place}")
        content = "\n".join(lines)
    state["rounds"] = 0
    return [
        {"event": "delta", "data": {"content": content}},
        {"event": "done", "data": {"ok": True}},
    ]


_FLOOR_WORDS = {
    "一": "1F",
    "二": "2F",
    "三": "3F",
    "四": "4F",
    "五": "5F",
    "六": "6F",
    "七": "7F",
    "八": "8F",
    "九": "9F",
    "十": "10F",
}
_FLOOR_LABELS = {value: f"{key}楼" for key, value in _FLOOR_WORDS.items()}


def _floor_code(text: str) -> str | None:
    matched = re.search(r"([一二三四五六七八九十]|\d{1,2})\s*[楼层]", text)
    if not matched:
        return None
    token = matched.group(1)
    if token.isdigit():
        return f"{int(token)}F"
    return _FLOOR_WORDS.get(token)


def _floor_place(floor: str | None) -> str:
    if not floor:
        return "全部楼层"
    return _FLOOR_LABELS.get(floor, floor.replace("F", "楼"))


def _on_floor(floor: str | None, room_floor: str, room_name: str) -> bool:
    if not floor:
        return True
    label = _FLOOR_LABELS.get(floor, "")
    return room_floor == floor or (label and (room_name.startswith(label) or label in room_name))


def _is_availability_ask(text: str) -> bool:
    if any(k in text for k in ("我的预约", "看看预约", "看看我的")):
        return False
    if any(k in text for k in ("帮我订", "帮我定", "帮我约", "预定", "预订", "订一间", "就订", "就这间")):
        return False
    if any(k in text for k in ("哪些", "有哪", "空闲", "有空", "空着", "哪几间")):
        return True
    looks_up = any(k in text for k in ("有吗", "有没有", "查一下", "查一查", "能不能"))
    return looks_up and any(k in text for k in ("会议室", "房间", "楼"))


def _explicit_room_book(text: str) -> bool:
    return bool(_room_codes(text)) and any(k in text for k in ("订", "定", "约", "预定", "预订"))


def _room_matches_message(room_name: str, message: str) -> bool:
    return any(code in message for code in _room_codes(room_name))


def _vague_afternoon(text: str) -> bool:
    return "下午" in text and re.search(r"\d{1,2}\s*点", text) is None


_CONFIRM_RE = re.compile(
    r"(那就这间|就这间|就订这间|就定这间|就约这间|订这间吧|定这间吧|约这间吧|"
    r"帮我订这间|帮我定这间|帮我约这间|确认这间|这间吧|就这个吧|就这个了|就它吧|就它了)"
)


def _is_room_confirm(text: str, offer: dict[str, Any] | None = None) -> bool:
    if "取消" in text:
        return False
    if _CONFIRM_RE.search(text) is not None:
        return True
    names = (offer or {}).get("rooms") or []
    if not names or re.search(r"(订|定|约|就|要|选)", text) is None:
        return False
    if any(name and name in text for name in names):
        return True
    hits = [name for name in names if name and _room_matches_message(name, text)]
    if _room_codes(text):
        return len(set(hits)) == 1
    return False


def _message_sets(text: str, key: str) -> bool:
    if key == "date":
        return any(word in text for word in ("今天", "明天", "后天")) or re.search(r"\d{1,2}月\d{1,2}日", text) is not None
    if key == "start_time":
        return any(word in text for word in ("上午", "下午", "晚上")) or re.search(r"\d{1,2}\s*点", text) is not None
    if key == "duration_min":
        return "小时" in text or "分钟" in text
    if key == "people":
        return re.search(r"\d{1,3}\s*个?\s*人", text) is not None
    return False


def _slots_for_confirm(slots: dict[str, Any], offer: dict[str, Any], message: str) -> dict[str, Any]:
    """确认时沿用上次展示的时间，除非这句话里明确改了。"""
    pinned = dict(slots)
    for key in ("date", "start_time", "duration_min"):
        if not _message_sets(message, key) and offer.get(key):
            pinned[key] = offer[key]
    if not _message_sets(message, "people"):
        if offer.get("people_assumed"):
            pinned.pop("people", None)
        elif offer.get("people"):
            pinned["people"] = offer["people"]
    return pinned


def _next_workday(day):
    now = _today()
    last = (now + timedelta(days=rules.MAX_ADVANCE_DAYS)).date()
    cursor = day
    while cursor <= last:
        if cursor.weekday() < 5:
            return cursor
        cursor += timedelta(days=1)
    return None


def _booking_key(user_id: int, item: SlotOut) -> str:
    raw = f"{user_id}:{item.room_id}:{item.start_at.isoformat()}:{item.end_at.isoformat()}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _book_room(
    db: Session,
    user: User,
    item: SlotOut,
    people: int,
) -> tuple[BookingOut, bool] | None:
    key = _booking_key(user.id, item)
    existing = booking_repo.get_by_idempotency(db, key)
    if existing and existing.status == "confirmed":
        return to_booking_out(existing), True
    try:
        booking = create_booking(
            db,
            user,
            BookingCreate(
                room_id=item.room_id,
                start_at=item.start_at,
                end_at=item.end_at,
                people=people,
                title="会议",
                source="chat",
            ),
            idempotency_key=key,
        )
        return booking, False
    except (BookingConflictError, ValueError):
        return None


def _search_for_offer(
    db: Session,
    slots: dict[str, Any],
    *,
    limit: int = 6,
    prefer_fit: bool | None = None,
) -> tuple[list[SlotOut], dict[str, Any], list[str]]:
    """用已有条件查空闲房间。缺的日期、时间和时长只用于这次推荐，并写进说明。"""
    assumptions: list[str] = []
    now = _today()
    date_given = bool(slots.get("date"))
    time_given = bool(slots.get("start_time"))
    duration_given = bool(slots.get("duration_min"))
    people_given = bool(slots.get("people"))

    date_s = str(slots.get("date") or "")
    if not date_s:
        base = now.date()
        if base.weekday() >= 5 or now.hour >= 17:
            base = base + timedelta(days=1)
        day = _next_workday(base)
        if day is None:
            raise ValueError("可预约的工作日已经排满了")
        date_s = day.isoformat()
        assumptions.append(f"日期暂按 {date_s}")

    start_time = str(slots.get("start_time") or "14:00")
    if not time_given:
        assumptions.append("开始时间暂按 14:00")

    duration = int(slots["duration_min"]) if duration_given else 60
    if not duration_given:
        assumptions.append("时长暂按 60 分钟")

    people = int(slots["people"]) if people_given else 1
    if not people_given:
        assumptions.append("人数还没说，先不按人数筛选；若直接确认，会按 1 人提交")

    window_fixed = date_given and time_given and duration_given
    later_times = ["15:00", "16:00", "17:00", "18:00"]
    last_error = "没有可用时间"
    for _ in range(8):
        try:
            items = tool_search_rooms(
                db,
                date=date_s,
                start_time=start_time,
                duration_min=duration,
                people=people,
                need_projector=bool(slots.get("need_projector") or False),
                need_video=bool(slots.get("need_video") or False),
                need_microphone=bool(slots.get("need_microphone") or False),
                limit=limit,
                prefer_fit=people_given if prefer_fit is None else prefer_fit,
            )
            offer = {
                "date": date_s,
                "start_time": start_time,
                "duration_min": duration,
                "people": people,
                "people_assumed": not people_given,
            }
            return items, offer, assumptions
        except ValueError as exc:
            last_error = str(exc)
            if window_fixed and "工作日" not in last_error:
                raise
            if not time_given and any(word in last_error for word in ("提前", "08:00", "21:00")):
                nxt_time = next((item for item in later_times if item > start_time), None)
                if nxt_time:
                    start_time = nxt_time
                    assumptions = [item for item in assumptions if not item.startswith("开始时间")]
                    assumptions.append(f"开始时间暂按 {start_time}")
                    continue
            current = datetime.fromisoformat(date_s).date()
            nxt = _next_workday(current + timedelta(days=1))
            if nxt is None:
                break
            date_s = nxt.isoformat()
            if not time_given:
                start_time = "14:00"
            assumptions = [
                item
                for item in assumptions
                if not item.startswith("日期") and not item.startswith("开始时间")
            ]
            assumptions.insert(0, f"日期改按 {date_s}（{last_error}）")
            if not time_given:
                assumptions.append(f"开始时间暂按 {start_time}")
    raise ValueError(last_error)


def _pick_confirmed_room(
    message: str,
    items: list[SlotOut],
    offer: dict[str, Any] | None,
) -> SlotOut | None:
    named = [item for item in items if item.room_name and _room_matches_message(item.room_name, message)]
    if len(named) == 1:
        return named[0]
    if len(named) > 1 or _room_codes(message):
        return None
    if not offer:
        return None
    wanted = offer.get("room_id")
    if wanted is not None:
        for item in items:
            if item.room_id == wanted:
                return item
        return None
    return None


def _recommend_events(
    db: Session,
    state: dict[str, Any],
    slots: dict[str, Any],
    *,
    lead: str = "",
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    try:
        has_floor = bool(slots.get("floor"))
        slots_out, offer, assumptions = _search_for_offer(
            db,
            slots,
            limit=50 if has_floor or slots.get("room_name") else 6,
            prefer_fit=False if has_floor or slots.get("room_name") else None,
        )
    except ValueError as exc:
        events.append({"event": "delta", "data": {"content": str(exc)}})
        events.append({"event": "done", "data": {"ok": False}})
        return events

    floor = slots.get("floor")
    if floor:
        slots_out = [item for item in slots_out if _on_floor(floor, item.floor, item.room_name)]

    if not slots_out:
        note = "这个条件暂时没有空闲会议室，可以换个时间，或打开表单再试。"
        if floor:
            people = int(slots["people"]) if slots.get("people") else None
            note = f"{_floor_place(floor)}这个时段没有可订的会议室。"
            if people:
                small = [
                    room.name
                    for room in room_repo.list_rooms(db)
                    if _on_floor(floor, room.floor, room.name) and room.capacity < people
                ]
                if small:
                    note += f"同楼层 {'、'.join(small)} 坐不下 {people} 人，没有改订其他楼层。"
        if assumptions:
            note = "；".join(assumptions) + "。\n" + note
        if lead:
            note = lead + note
        events.append({"event": "delta", "data": {"content": note}})
        events.append(
            {"event": "card", "data": {"type": "conflict", "slots": slots, "path": "/bookings/new"}}
        )
        events.append({"event": "done", "data": {"ok": True}})
        state["offer"] = None
        return events

    named = str(slots.get("room_name") or "").strip()
    if named:
        preferred = [item for item in slots_out if named in item.room_name]
        if not preferred:
            events.append({
                "event": "delta",
                "data": {"content": f"没有订到编号 {named} 的会议室，也没有改订其他房间。"},
            })
            events.append({"event": "done", "data": {"ok": True}})
            state["offer"] = None
            return events
        slots_out = preferred

    primary = slots_out[0]
    offer = {
        **offer,
        "room_id": primary.room_id,
        "room_name": primary.room_name,
        "rooms": [item.room_name for item in slots_out],
    }
    state["offer"] = offer
    state["rounds"] = 0

    when = f"{offer['date']} {offer['start_time']}，{offer['duration_min']} 分钟"
    if not offer.get("people_assumed"):
        when += f"，{offer['people']} 人"
    lines = []
    if lead:
        lines.append(lead.rstrip())
    if assumptions:
        lines.append("有些信息还没说全，我先按这些假设列出可订的房间：" + "；".join(assumptions) + "。")
    lines.append(f"为你找到 {len(slots_out)} 个可选会议室（{when}）：")
    for index, item in enumerate(slots_out, start=1):
        lines.append(f"{index}. {item.room_name}（{item.campus} {item.building}{item.floor}）— {item.reason}")
    lines.append(
        f"要订第 1 间「{primary.room_name}」，直接说「那就这间吧」，我会帮你提交。"
        f"也可以说房间名，例如「就订{primary.room_name}」。想自己核对后再提交，点卡片上的「就这间」。"
    )
    card_slots = {
        **slots,
        "date": offer["date"],
        "start_time": offer["start_time"],
        "duration_min": offer["duration_min"],
        "people": None if offer.get("people_assumed") else offer["people"],
    }
    events.append({"event": "delta", "data": {"content": "\n".join(lines)}})
    events.append(
        {
            "event": "card",
            "data": {
                "type": "recommend",
                "slots": card_slots,
                "items": [item.model_dump(mode="json") for item in slots_out],
            },
        }
    )
    events.append({"event": "done", "data": {"ok": True}})
    return events


def _booked_events(
    state: dict[str, Any],
    booking: BookingOut,
    *,
    already: bool,
    when: str,
) -> list[dict[str, Any]]:
    if already:
        content = (
            f"这个时段的 {booking.room_name} 已经预约过了（#{booking.id}，{when}），没有重复提交。"
            "可以在「我的预约」里查看或取消。"
        )
    else:
        content = (
            f"已按你的确认提交 {booking.room_name}（#{booking.id}）。"
            f"时间 {when}。可以在「我的预约」里查看或取消。"
        )
    state["slots"] = {}
    state["rounds"] = 0
    state["offer"] = None
    return [
        {"event": "delta", "data": {"content": content}},
        {
            "event": "card",
            "data": {
                "type": "booked",
                "booking_id": booking.id,
                "room_name": booking.room_name,
                "start_at": booking.start_at.isoformat(),
                "end_at": booking.end_at.isoformat(),
            },
        },
        {"event": "done", "data": {"ok": True}},
    ]


def _availability_events(
    db: Session,
    state: dict[str, Any],
    slots: dict[str, Any],
    message: str,
) -> list[dict[str, Any]]:
    """回答「有哪些空闲会议室」，只列空闲情况，不指定默认下单房间。"""
    events: list[dict[str, Any]] = []
    try:
        _, offer, assumptions = _search_for_offer(db, slots, limit=1, prefer_fit=False)
    except ValueError as exc:
        events.append({"event": "delta", "data": {"content": str(exc)}})
        events.append({"event": "done", "data": {"ok": False}})
        return events

    floor = slots.get("floor") or _floor_code(message)
    people = int(slots["people"]) if slots.get("people") else 1
    duration = int(offer["duration_min"])
    if re.search(r"\d{1,2}\s*点", message):
        starts = [offer["start_time"]]
        window = offer["start_time"]
    elif "上午" in message:
        starts = ["09:00", "10:00", "11:00"]
        window = "上午 09:00–12:00"
    else:
        starts = ["14:00", "15:00", "16:00", "17:00"]
        window = "下午 14:00–18:00"
    catalog = [
        room for room in room_repo.list_rooms(db)
        if _on_floor(floor, room.floor, room.name)
    ]
    fitting = [room for room in catalog if room.capacity >= people]
    free: dict[int, list[str]] = {room.id: [] for room in fitting}
    shown: dict[int, SlotOut] = {}
    for start in starts:
        try:
            items = tool_search_rooms(
                db,
                date=offer["date"],
                start_time=start,
                duration_min=duration,
                people=people,
                need_projector=bool(slots.get("need_projector") or False),
                need_video=bool(slots.get("need_video") or False),
                need_microphone=bool(slots.get("need_microphone") or False),
                limit=50,
                prefer_fit=False,
            )
        except ValueError:
            continue
        for item in items:
            if item.room_id not in free:
                continue
            if start not in free[item.room_id]:
                free[item.room_id].append(start)
            shown.setdefault(item.room_id, item)

    lines: list[str] = []
    if assumptions:
        lines.append("有些信息还没说全，我先按这些条件查看：" + "；".join(assumptions) + "。")
    if not catalog:
        lines.append(f"没有找到{_floor_place(floor)}的会议室。")
        events.append({"event": "delta", "data": {"content": "\n".join(lines)}})
        events.append({"event": "done", "data": {"ok": True}})
        state["offer"] = None
        return events
    by_floor: dict[str, list[Any]] = {}
    for room in catalog:
        by_floor.setdefault(room.floor or "", []).append(room)
    example = ""
    for level, rooms_on_level in by_floor.items():
        level_fit = [room for room in rooms_on_level if room.capacity >= people]
        level_small = [room for room in rooms_on_level if room.capacity < people]
        place = _floor_place(level)
        lines.append(
            f"{place}能容纳 {people} 人的会议室有 {len(level_fit)} 间。"
            f"下面是 {offer['date']} {window} 的空闲情况（按 {duration} 分钟查看）："
        )
        if not level_fit:
            lines.append("这一层没有能坐下的会议室。")
        for index, room in enumerate(level_fit, start=1):
            times = free.get(room.id) or []
            if times:
                if len(times) == len(starts):
                    status = f"{times[0]}–{window.split('–')[-1]} 都可约" if "–" in window else f"{'、'.join(times)} 可约"
                else:
                    status = "、".join(times) + " 可约"
            else:
                status = "这个时段没有空"
            lines.append(f"{index}. {room.name}，容量 {room.capacity} 人：{status}")
            if not example:
                codes = _room_codes(room.name)
                example = codes[0] if codes else room.name
        if level_small:
            names = "、".join(f"{room.name}（{room.capacity}人）" for room in level_small)
            lines.append(f"同楼层还有 {names}，坐不下 {people} 人，所以没有放进空闲结果。")
    if not example and fitting:
        codes = _room_codes(fitting[0].name)
        example = codes[0] if codes else fitting[0].name
    lines.append(f"要订哪一间，直接说房间号，例如「帮我订{example or '房间号'}」。我不会自行改订别的房间。")
    state["offer"] = {
        **offer,
        "room_id": None,
        "room_name": None,
        "rooms": [item.room_name for item in shown.values()],
    }
    state["rounds"] = 0
    events.append({"event": "delta", "data": {"content": "\n".join(lines)}})
    events.append(
        {
            "event": "card",
            "data": {
                "type": "recommend",
                "slots": {
                    **slots,
                    "date": offer["date"],
                    "start_time": offer["start_time"],
                    "duration_min": duration,
                    "people": None if not slots.get("people") else people,
                },
                "items": [item.model_dump(mode="json") for item in shown.values()],
            },
        }
    )
    events.append({"event": "done", "data": {"ok": True}})
    return events


def _named_room_miss(db: Session, code: str, slots: dict[str, Any], offer: dict[str, Any]) -> str:
    from app.repositories import room_repo

    matches = [room for room in room_repo.list_rooms(db) if code in room.name]
    when = f"{offer['date']} {offer['start_time']}"
    if not matches:
        return f"没有找到编号 {code} 的会议室，所以没有下单。"
    room = matches[0]
    people = int(slots["people"]) if slots.get("people") else None
    if people and room.capacity < people:
        return f"{room.name} 只能坐 {room.capacity} 人，坐不下 {people} 人，所以没有改订其他房间。"
    return f"{room.name} 在 {when} 没有空，所以没有改订其他房间。可以说一个别的时间，或改问「明天下午有哪些空闲会议室」。"


def _book_named_room(
    db: Session,
    state: dict[str, Any],
    slots: dict[str, Any],
    user: User,
    code: str,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    try:
        slots_out, offer, assumptions = _search_for_offer(db, slots, limit=20, prefer_fit=False)
    except ValueError as exc:
        events.append({"event": "delta", "data": {"content": str(exc)}})
        events.append({"event": "done", "data": {"ok": False}})
        return events
    matched = [item for item in slots_out if code in item.room_name]
    if len(matched) > 1:
        names = "、".join(item.room_name for item in matched)
        events.append({"event": "delta", "data": {"content": f"编号 {code} 对应多间会议室：{names}。请说完整房间名，我不会自行挑一间。"}})
        events.append({"event": "done", "data": {"ok": True}})
        return events
    if len(matched) != 1:
        note = _named_room_miss(db, code, slots, offer)
        if assumptions:
            note = "；".join(assumptions) + "。\n" + note
        events.append({"event": "delta", "data": {"content": note}})
        events.append({"event": "done", "data": {"ok": True}})
        return events
    chosen = matched[0]
    people = int(slots["people"]) if slots.get("people") else int(offer["people"])
    booked = _book_room(db, user, chosen, people)
    if not booked:
        events.append({"event": "delta", "data": {"content": f"{chosen.room_name} 这个时段没订上，没有改订其他房间。"}})
        events.append({"event": "done", "data": {"ok": True}})
        return events
    booking, already = booked
    when = f"{offer['date']} {offer['start_time']}，{offer['duration_min']} 分钟，{people} 人"
    if assumptions:
        when = "；".join(assumptions) + "。按此提交，" + when
    events.extend(_booked_events(state, booking, already=already, when=when))
    return events


def _attach_hint(events: list[dict[str, Any]], hint: str) -> None:
    if not hint:
        return
    for item in reversed(events):
        if item.get("event") == "delta":
            item["data"]["content"] = (item["data"].get("content") or "") + "\n" + hint
            return


def _text_events(intent: str, agent: str, content: str, *, handoff: bool = False) -> list[dict[str, Any]]:
    return [
        {"event": "intent", "data": {"intent": intent, "agent": agent, "handoff": handoff}},
        {"event": "delta", "data": {"content": content}},
        {"event": "done", "data": {"ok": True}},
    ]


def run_agent(
    db: Session,
    *,
    user_message: str,
    session_id: str,
    provider: str | None = None,
    user: User | None = None,
) -> list[dict[str, Any]]:
    """Router 先分流。预约仍交给原来的 Booking Agent，规则和知识走另外两个 Agent。"""
    from app.agent.analytics_agent import answer_profile, recommendation_hint
    from app.agent.handoff import create_handoff
    from app.agent.knowledge_agent import answer_question
    from app.agent.router_agent import clarify_reply, handoff_reply, route_message

    decision = route_message(user_message)
    if decision.handoff:
        if user is None:
            return _text_events(decision.intent, "human", "需要先登录才能转给行政。", handoff=True)
        create_handoff(db, user, user_message, decision.reason)
        return _text_events(decision.intent, "human", handoff_reply(decision.reason), handoff=True)
    if decision.agent == "knowledge":
        return _text_events("faq", "knowledge", answer_question(db, user_message))
    if decision.agent == "analytics":
        if user is None:
            return _text_events("analytics", "analytics", "登录后才能查看你的预约习惯和取消风险。")
        return _text_events("analytics", "analytics", answer_profile(db, user))
    if decision.confidence < 0.65 or decision.intent == "other":
        return _text_events("other", "router", clarify_reply())
    if decision.intent == "reschedule":
        return _text_events(
            "reschedule",
            "booking",
            "改期还没有单独办理。可以先在「我的预约」里取消，再说一次新的时间。需要人工协助时说「转人工」。",
        )
    if decision.intent == "waitlist":
        return _text_events(
            "waitlist",
            "booking",
            "候补排队还没有开放。这个时段如果没有空房，可以说一个别的时间，或说「转人工」。",
        )

    events = _run_booking_agent(
        db,
        user_message=user_message,
        session_id=session_id,
        provider=provider,
        user=user,
    )
    if user is not None and decision.intent in {"book_room", "query_room"}:
        _attach_hint(events, recommendation_hint(db, user))
    if events and events[0].get("event") == "intent":
        events[0]["data"]["agent"] = "booking"
        events[0]["data"]["route"] = decision.intent
    return events


def _run_booking_agent(
    db: Session,
    *,
    user_message: str,
    session_id: str,
    provider: str | None = None,
    user: User | None = None,
) -> list[dict[str, Any]]:
    """Booking Agent：查空闲、按房间号预约、取消。"""
    events: list[dict[str, Any]] = []
    state = _get_session(session_id)

    if _is_inventory_ask(user_message):
        events.append({"event": "intent", "data": {"intent": "query"}})
        events.extend(_inventory_events(db, state))
        return events

    try:
        if llm_enabled(provider):
            try:
                parsed = _llm_extract(user_message, provider)
            except (LLMError, ValueError, KeyError):
                parsed = _rule_extract(user_message)
                parsed["reply"] = "云端模型暂不可用，我改用本地规则帮你继续。"
        else:
            parsed = _rule_extract(user_message)
            if parsed["intent"] == "book":
                parsed["reply"] = "（本地规则模式）我先帮你整理预约需求。"
    except Exception as exc:  # noqa: BLE001
        return [{"event": "error", "data": {"message": str(exc)}}]

    ruled = _rule_extract(user_message)
    parsed_slots = parsed.setdefault("slots", {})
    for key in ("room_name", "floor", "people"):
        if ruled["slots"].get(key):
            parsed_slots[key] = ruled["slots"][key]
    if _is_availability_ask(user_message):
        parsed["intent"] = "query"

    intent = parsed.get("intent") or "other"
    confirm = _is_room_confirm(user_message, state.get("offer"))
    if confirm or _explicit_room_book(user_message):
        intent = "book"
    events.append({"event": "intent", "data": {"intent": intent}})

    slots = _merge_slots(state["slots"], parsed.get("slots") or {})
    state["slots"] = slots
    events.append({"event": "slot", "data": {"slots": slots}})

    if _is_availability_ask(user_message) and not _explicit_room_book(user_message):
        events.extend(_availability_events(db, state, slots, user_message))
        return events

    room_code = str(slots.get("room_name") or "")
    if _explicit_room_book(user_message) and user is not None and room_code:
        events.extend(_book_named_room(db, state, slots, user, room_code))
        return events

    if confirm and user is not None and state.get("offer"):
        confirm_slots = _slots_for_confirm(slots, state["offer"], user_message)
        try:
            slots_out, offer, _assumptions = _search_for_offer(db, confirm_slots, limit=20)
        except ValueError as exc:
            events.append({"event": "delta", "data": {"content": str(exc)}})
            events.append({"event": "done", "data": {"ok": False}})
            return events
        chosen = _pick_confirmed_room(user_message, slots_out, state.get("offer"))
        if chosen is not None:
            people = int(confirm_slots["people"]) if confirm_slots.get("people") else int(offer["people"])
            booked = _book_room(db, user, chosen, people)
            if booked:
                booking, already = booked
                when = (
                    f"{offer['date']} {offer['start_time']}，{offer['duration_min']} 分钟，{people} 人"
                )
                events.extend(_booked_events(state, booking, already=already, when=when))
                return events
            events.extend(
                _recommend_events(
                    db,
                    state,
                    slots,
                    lead=f"{chosen.room_name} 这个时段没订上。下面是还能订的房间，确定后说「那就这间吧」。\n",
                )
            )
            return events
        if state.get("offer") and not any(
            item.room_id == state["offer"].get("room_id") for item in slots_out
        ):
            previous = state["offer"].get("room_name") or "刚才那间"
            events.extend(
                _recommend_events(
                    db,
                    state,
                    slots,
                    lead=f"{previous} 现在订不了。换了几间可选的，确定后说「那就这间吧」。\n",
                )
            )
            return events

    if intent != "book":
        text = parsed.get("reply") or "我主要帮你预订会议室。可以直接说：帮我约明天下午 8 人，要投影，一小时。"
        events.append({"event": "delta", "data": {"content": text}})
        events.append({"event": "done", "data": {"ok": True}})
        return events

    lead = ""
    if confirm and not state.get("offer"):
        lead = "还没有可以确认的房间。我先列出可选会议室，你说「那就这间吧」我就提交第 1 间。\n"
    events.extend(_recommend_events(db, state, slots, lead=lead))
    return events
