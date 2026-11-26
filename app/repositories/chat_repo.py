from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.attributes import flag_modified

from app.models import ChatMessage, ChatSession

GREETING = "你好，我是会议室助手。直接说需求即可，例如：帮我约明天下午，8 个人，要投影，一小时。"
DEFAULT_TITLE = "新对话"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def list_sessions(db: Session, user_id: int) -> list[ChatSession]:
    stmt = (
        select(ChatSession)
        .where(ChatSession.user_id == user_id)
        .order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())
    )
    return list(db.scalars(stmt).all())


def get_owned(db: Session, user_id: int, session_id: int) -> ChatSession | None:
    stmt = (
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(ChatSession.id == session_id, ChatSession.user_id == user_id)
    )
    return db.scalars(stmt).first()


def create_session(db: Session, user_id: int) -> ChatSession:
    now = _now()
    session = ChatSession(
        user_id=user_id,
        title=DEFAULT_TITLE,
        agent_state={"slots": {}, "rounds": 0},
        created_at=now,
        updated_at=now,
    )
    db.add(session)
    db.flush()
    db.add(
        ChatMessage(
            session_id=session.id,
            role="bot",
            text=GREETING,
            cards=[],
            created_at=now,
        )
    )
    db.commit()
    created = get_owned(db, user_id, session.id)
    if created is None:
        raise RuntimeError("聊天记录创建后未能读取")
    return created


def delete_session(db: Session, session: ChatSession) -> None:
    db.delete(session)
    db.commit()


def apply_title(session: ChatSession, text: str) -> None:
    if session.title != DEFAULT_TITLE:
        return
    compact = " ".join(text.split())
    if not compact:
        return
    session.title = compact if len(compact) <= 18 else compact[:18] + "…"


def add_message(
    db: Session,
    session: ChatSession,
    role: str,
    text: str,
    cards: list | None = None,
) -> ChatMessage:
    now = _now()
    message = ChatMessage(
        session_id=session.id,
        role=role,
        text=text,
        cards=cards or [],
        created_at=now,
    )
    db.add(message)
    session.updated_at = now
    return message


def save_agent_state(session: ChatSession, state: dict | None) -> None:
    raw = state or {}
    slots = raw.get("slots") or {}
    offer = raw.get("offer") if isinstance(raw.get("offer"), dict) else None
    session.agent_state = {
        "slots": dict(slots) if isinstance(slots, dict) else {},
        "rounds": int(raw.get("rounds") or 0),
        "offer": offer,
    }
    flag_modified(session, "agent_state")
