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
from app.repositories import booking_repo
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
    }
    intent = "other"
    if "取消" in text:
        intent = "cancel"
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

    m_room = re.search(r"([A-Za-z]\d{3})", text)
    if m_room:
        slots["room_name"] = m_room.group(1).upper()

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
    hits = []
    for name in names:
        for token in re.findall(r"\d{2,4}(?:-\d+)?", name):
            head = token.split("-")[0]
            if token in text or head in text:
                hits.append(name)
                break
    return len(set(hits)) == 1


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
                limit=6,
                prefer_fit=people_given,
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
    named = [item for item in items if item.room_name and item.room_name in message]
    if len(named) == 1:
        return named[0]
    if len(named) > 1:
        return None
    partial: list[SlotOut] = []
    for item in items:
        for token in re.findall(r"\d{2,4}(?:-\d+)?", item.room_name):
            if token in message:
                partial.append(item)
                break
    if len(partial) == 1:
        return partial[0]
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
        slots_out, offer, assumptions = _search_for_offer(db, slots)
    except ValueError as exc:
        events.append({"event": "delta", "data": {"content": str(exc)}})
        events.append({"event": "done", "data": {"ok": False}})
        return events

    if not slots_out:
        note = "这个条件暂时没有空闲会议室，可以换个时间，或打开表单再试。"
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
        preferred = [item for item in slots_out if named in item.room_name or item.room_name in named]
        rest = [item for item in slots_out if item not in preferred]
        slots_out = preferred + rest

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


def run_agent(
    db: Session,
    *,
    user_message: str,
    session_id: str,
    provider: str | None = None,
    user: User | None = None,
) -> list[dict[str, Any]]:
    """返回一组 SSE 事件：intent/slot/delta/card/done/error。"""
    events: list[dict[str, Any]] = []
    state = _get_session(session_id)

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

    intent = parsed.get("intent") or "other"
    confirm = _is_room_confirm(user_message, state.get("offer"))
    if confirm:
        intent = "book"
    events.append({"event": "intent", "data": {"intent": intent}})

    slots = _merge_slots(state["slots"], parsed.get("slots") or {})
    state["slots"] = slots
    events.append({"event": "slot", "data": {"slots": slots}})

    if confirm and user is not None and state.get("offer"):
        confirm_slots = _slots_for_confirm(slots, state["offer"], user_message)
        try:
            slots_out, offer, _assumptions = _search_for_offer(db, confirm_slots)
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
