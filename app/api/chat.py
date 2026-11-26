import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agent.runner import export_session, import_session, run_agent
from app.api.deps import get_current_user
from app.db import get_db
from app.repositories import chat_repo
from app.schemas import ChatIn, ChatSessionDetail, ChatSessionOut

router = APIRouter(prefix="/api", tags=["chat"])


def _bot_from_events(events: list[dict]) -> tuple[str, list]:
    parts: list[str] = []
    cards: list = []
    for item in events:
        event = item.get("event")
        data = item.get("data") or {}
        if event == "delta":
            parts.append(data.get("content") or "")
        elif event == "error":
            parts.append(data.get("message") or "出错了")
        elif event == "card":
            cards.append(data)
    return "".join(parts), cards


def _owned_or_404(db: Session, user_id: int, session_id: int):
    session = chat_repo.get_owned(db, user_id, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="聊天记录不存在")
    return session


@router.get("/chat/sessions", response_model=list[ChatSessionOut])
def list_sessions(db: Session = Depends(get_db), user=Depends(get_current_user)) -> list:
    return chat_repo.list_sessions(db, user.id)


@router.post("/chat/sessions", response_model=ChatSessionDetail, status_code=201)
def create_session(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return chat_repo.create_session(db, user.id)


@router.get("/chat/sessions/{session_id}", response_model=ChatSessionDetail)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return _owned_or_404(db, user.id, session_id)


@router.delete("/chat/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> None:
    session = _owned_or_404(db, user.id, session_id)
    chat_repo.delete_session(db, session)


@router.post("/chat")
def chat(
    payload: ChatIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> StreamingResponse:
    conversation = None
    text = payload.message
    if payload.conversation_id is not None:
        text = payload.message.strip()
        if not text:
            raise HTTPException(status_code=400, detail="消息不能为空")
        conversation = _owned_or_404(db, user.id, payload.conversation_id)
        chat_repo.apply_title(conversation, text)
        chat_repo.add_message(db, conversation, "user", text)
        agent_key = f"{user.id}:c{conversation.id}"
        import_session(agent_key, conversation.agent_state or {})
        db.commit()
    else:
        agent_key = f"{user.id}:{payload.session_id}"

    try:
        events = run_agent(
            db,
            user_message=text,
            session_id=agent_key,
            provider=payload.provider,
            user=user,
        )
    except Exception as exc:  # noqa: BLE001
        events = [{"event": "error", "data": {"message": str(exc)}}]

    if conversation is not None:
        conversation = _owned_or_404(db, user.id, payload.conversation_id)
        bot_text, cards = _bot_from_events(events)
        chat_repo.add_message(db, conversation, "bot", bot_text, cards)
        chat_repo.save_agent_state(conversation, export_session(agent_key))
        db.commit()

    def event_stream():
        for item in events:
            data = json.dumps(item["data"], ensure_ascii=False)
            yield f"event: {item['event']}\ndata: {data}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
