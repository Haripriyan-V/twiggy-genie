from __future__ import annotations

import asyncio
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.agent.orchestrator import run_agent_turn
from app.auth.service import bearer_scheme, get_current_user
from app.database.session import SessionLocal, get_db
from app.models.models import ChatMessage, Conversation, User
from app.schemas.schemas import AgentChatRequest, AgentChatResponse

router = APIRouter(prefix="/agent", tags=["Genie Agent"])


@router.post("/chat", response_model=AgentChatResponse)
async def chat_with_genie(
    payload: AgentChatRequest,
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AgentChatResponse:
    return await run_agent_turn(
        db=db,
        asgi_app=request.app,
        user=user,
        bearer_token=credentials.credentials,
        message=payload.message,
        conversation_id=payload.conversation_id,
    )


@router.post("/chat/stream")
async def chat_with_genie_stream(
    payload: AgentChatRequest,
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    user: User = Depends(get_current_user),
):
    user_id = user.id
    token = credentials.credentials
    app_ref = request.app

    async def event_stream():
        yield {"event": "status", "data": json.dumps({"stage": "Connecting to Twiggy MCP server..."})}
        stream_db = SessionLocal()
        try:
            stream_user = stream_db.get(User, user_id)
            result = await run_agent_turn(
                db=stream_db,
                asgi_app=app_ref,
                user=stream_user,
                bearer_token=token,
                message=payload.message,
                conversation_id=payload.conversation_id,
            )
        finally:
            stream_db.close()

        for tc in result.tool_calls:
            yield {"event": "tool_call", "data": json.dumps(tc.model_dump(mode="json"))}
            await asyncio.sleep(0.02)

        words = result.reply.split(" ")
        chunk_size = 6
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i : i + chunk_size])
            if i + chunk_size < len(words):
                chunk += " "
            yield {"event": "token", "data": json.dumps({"text": chunk})}
            await asyncio.sleep(0.015)

        yield {"event": "done", "data": json.dumps(result.model_dump(mode="json"))}

    return EventSourceResponse(event_stream())


@router.get("/conversations")
def list_conversations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[dict]:
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "updated_at": c.updated_at.isoformat(),
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}")
def get_conversation_messages(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "tool_calls": m.tool_calls_json or [],
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }
