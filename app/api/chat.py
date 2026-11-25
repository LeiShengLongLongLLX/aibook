import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agent.runner import run_agent
from app.api.deps import get_current_user
from app.db import get_db
from app.schemas import ChatIn

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def chat(
    payload: ChatIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> StreamingResponse:
    session_id = f"{user.id}:{payload.session_id}"
    events = run_agent(
        db,
        user_message=payload.message,
        session_id=session_id,
        provider=payload.provider,
    )

    def event_stream():
        for item in events:
            data = json.dumps(item["data"], ensure_ascii=False)
            yield f"event: {item['event']}\ndata: {data}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
