"""
Chat Router — Streaming message endpoint using Server-Sent Events (SSE).

Handles user message submission, agent routing, and SSE streaming of responses.
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db, Session as DBSession, Message, Artifact
from app.agent.router import route_message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sessions", tags=["chat"])


# ── Schemas ─────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    content: str
    api_key: Optional[str] = None  # Optional per-request API key


# ── SSE Stream ──────────────────────────────────────────────────────

async def sse_stream(
    session_id: str,
    user_content: str,
    conversation_history: list[dict],
    db_factory,
):
    """
    Server-Sent Events generator.
    Routes the message through the agent and streams events.
    """
    full_response = []
    artifacts_to_save = []

    try:
        async for event in route_message(user_content, conversation_history):
            event_type = event.get("type", "")

            if event_type == "token":
                content = event.get("content", "")
                full_response.append(content)
                yield f"data: {json.dumps({'type': 'token', 'content': content})}\n\n"

            elif event_type == "artifact":
                artifact_data = event.get("artifact", {})
                artifacts_to_save.append(artifact_data)
                yield f"data: {json.dumps({'type': 'artifact', 'artifact': artifact_data})}\n\n"

            elif event_type == "sources":
                sources = event.get("sources", [])
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

            elif event_type == "done":
                # Save assistant message and artifacts to DB
                assistant_content = "".join(full_response)
                if assistant_content.strip():
                    async with db_factory() as db:
                        try:
                            # Save assistant message
                            assistant_msg = Message(
                                id=str(uuid.uuid4()),
                                session_id=session_id,
                                role="assistant",
                                content=assistant_content,
                            )
                            db.add(assistant_msg)
                            await db.flush()

                            # Save artifacts
                            for art_data in artifacts_to_save:
                                artifact = Artifact(
                                    id=str(uuid.uuid4()),
                                    message_id=assistant_msg.id,
                                    type=art_data.get("type", "markdown"),
                                    title=art_data.get("title", "Untitled"),
                                    content=art_data.get("content", ""),
                                    language=art_data.get("language"),
                                )
                                db.add(artifact)

                            # Update session timestamp and auto-title
                            result = await db.execute(
                                select(DBSession).where(DBSession.id == session_id)
                            )
                            session = result.scalar_one_or_none()
                            if session:
                                session.updated_at = datetime.now(timezone.utc)
                                if session.title == "New Chat":
                                    # Auto-title from first user message
                                    session.title = user_content[:50] + (
                                        "..." if len(user_content) > 50 else ""
                                    )

                            await db.commit()
                        except Exception as e:
                            logger.error(f"Failed to save message: {e}")
                            await db.rollback()

                yield f"data: {json.dumps({'type': 'done'})}\n\n"

    except Exception as e:
        logger.error(f"SSE stream error: {e}")
        yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"


# ── Endpoints ───────────────────────────────────────────────────────

@router.post("/{session_id}/messages")
async def send_message(
    session_id: str,
    body: ChatMessage,
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message in a session.
    Returns a streaming SSE response with the assistant's reply.
    """
    # Verify session exists
    result = await db.execute(
        select(DBSession).where(DBSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Save user message
    user_msg = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="user",
        content=body.content,
    )
    db.add(user_msg)
    await db.flush()

    # Load conversation history
    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()
    conversation_history = [
        {"role": m.role, "content": m.content} for m in messages
    ]

    # Commit user message before streaming
    await db.commit()

    # Get session factory for saving within the stream
    from app.database import get_session_factory
    db_factory = get_session_factory()

    return StreamingResponse(
        sse_stream(session_id, body.content, conversation_history, db_factory),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
