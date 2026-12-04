"""把 Router 转人工的结果写成管理员可见的摘要。"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HandoffTicket, User

_REASON_TEXT = {
    "manual": "用户要求转人工",
    "complaint": "投诉",
    "abuse": "不当内容",
    "privilege": "要求越过权限订专属房间",
}


def create_handoff(db: Session, user: User, message: str, reason: str) -> HandoffTicket:
    label = _REASON_TEXT.get(reason, "需要人工处理")
    summary = f"{user.name}（{user.employee_no}）{label}：{message.strip()[:180]}"
    ticket = HandoffTicket(
        user_id=user.id,
        employee_no=user.employee_no,
        user_name=user.name,
        message=message.strip(),
        reason=reason,
        summary=summary,
        status="open",
        created_at=datetime.now(timezone.utc),
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_handoffs(db: Session) -> list[HandoffTicket]:
    stmt = select(HandoffTicket).order_by(HandoffTicket.created_at.desc())
    return list(db.scalars(stmt).all())


def close_handoff(db: Session, ticket_id: int) -> HandoffTicket | None:
    ticket = db.get(HandoffTicket, ticket_id)
    if ticket is None:
        return None
    ticket.status = "closed"
    db.commit()
    db.refresh(ticket)
    return ticket
