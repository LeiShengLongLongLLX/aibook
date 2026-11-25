from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.agent.tools.booking_tools import tool_search_rooms
from app.domain import rules
from app.llm_gateway import LLMError, chat_completion, extract_json_object, llm_enabled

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
    SESSION_STATE[session_id] = {
        "slots": dict(slots) if isinstance(slots, dict) else {},
        "rounds": int(raw.get("rounds") or 0),
    }


def export_session(session_id: str) -> dict[str, Any]:
    state = SESSION_STATE.get(session_id) or {}
    slots = state.get("slots") or {}
    return {
        "slots": dict(slots) if isinstance(slots, dict) else {},
        "rounds": int(state.get("rounds") or 0),
    }


def _merge_slots(dst: dict[str, Any], src: dict[str, Any]) -> dict[str, Any]:
    for key, value in src.items():
        if value is not None and value != "":
            dst[key] = value
    return dst


def _missing_required(slots: dict[str, Any]) -> list[str]:
    missing = []
    for key in rules.REQUIRED_SLOTS:
        if not slots.get(key):
            missing.append(key)
    return missing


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
    elif any(k in text for k in ("订一间", "预定", "预订", "会议室", "开会", "帮我约", "想约", "预约一下", "约明天", "约后天", "约今天")):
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


def _ask_for_missing(missing: list[str]) -> str:
    labels = {
        "date": "哪一天",
        "start_time": "大概几点开始",
        "duration_min": "开多久（例如 1 小时）",
        "people": "几个人参加",
    }
    asks = [labels[m] for m in missing if m in labels]
    return "还需要确认：" + "、".join(asks) + "？"


def run_agent(
    db: Session,
    *,
    user_message: str,
    session_id: str,
    provider: str | None = None,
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
    events.append({"event": "intent", "data": {"intent": intent}})

    slots = _merge_slots(state["slots"], parsed.get("slots") or {})
    state["slots"] = slots
    events.append({"event": "slot", "data": {"slots": slots}})

    if intent != "book":
        text = parsed.get("reply") or "我主要帮你预订会议室。可以直接说：帮我约明天下午 8 人，要投影，一小时。"
        events.append({"event": "delta", "data": {"content": text}})
        events.append({"event": "done", "data": {"ok": True}})
        return events

    missing = _missing_required(slots)
    if missing:
        state["rounds"] = int(state.get("rounds") or 0) + 1
        if state["rounds"] >= rules.MAX_CLARIFY_ROUNDS:
            events.append(
                {
                    "event": "delta",
                    "data": {
                        "content": "信息还不太全，我帮你打开表单页，已识别的内容会预填进去。"
                    },
                }
            )
            events.append(
                {
                    "event": "card",
                    "data": {
                        "type": "form_fallback",
                        "slots": slots,
                        "path": "/bookings/new",
                    },
                }
            )
            events.append({"event": "done", "data": {"ok": True}})
            state["rounds"] = 0
            return events

        events.append({"event": "delta", "data": {"content": _ask_for_missing(missing)}})
        events.append({"event": "done", "data": {"ok": True}})
        return events

    try:
        slots_out = tool_search_rooms(
            db,
            date=slots["date"],
            start_time=slots["start_time"],
            duration_min=int(slots["duration_min"]),
            people=int(slots["people"]),
            need_projector=bool(slots.get("need_projector") or False),
            need_video=bool(slots.get("need_video") or False),
            need_microphone=bool(slots.get("need_microphone") or False),
        )
    except ValueError as exc:
        events.append({"event": "delta", "data": {"content": str(exc)}})
        events.append({"event": "done", "data": {"ok": False}})
        return events

    if not slots_out:
        events.append(
            {
                "event": "delta",
                "data": {"content": "这个条件暂时没有空闲会议室，可以换个时间，或打开表单再试。"},
            }
        )
        events.append(
            {
                "event": "card",
                "data": {"type": "conflict", "slots": slots, "path": "/bookings/new"},
            }
        )
        events.append({"event": "done", "data": {"ok": True}})
        return events

    lines = [
        f"为你找到 {len(slots_out)} 个可选会议室（{slots['date']} {slots['start_time']}，"
        f"{slots['duration_min']} 分钟，{slots['people']} 人）："
    ]
    for i, item in enumerate(slots_out, start=1):
        lines.append(
            f"{i}. {item.room_name}（{item.campus} {item.building}{item.floor}）— {item.reason}"
        )
    lines.append("点卡片即可进入确认页提交预约。")
    events.append({"event": "delta", "data": {"content": "\n".join(lines)}})
    events.append(
        {
            "event": "card",
            "data": {
                "type": "recommend",
                "slots": slots,
                "items": [s.model_dump(mode="json") for s in slots_out],
            },
        }
    )
    events.append({"event": "done", "data": {"ok": True}})
    state["rounds"] = 0
    return events
