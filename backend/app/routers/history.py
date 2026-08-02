"""
History Router — Global message history across all sessions.

Provides a paginated endpoint to query all messages regardless of session,
useful for search and analytics.
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, Message, Session as DBSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/history", tags=["history"])


# ── Schemas ─────────────────────────────────────────────────────────

class HistoryMessage(BaseModel):
    id: str
    session_id: str
    session_title: Optional[str] = None
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    messages: list[HistoryMessage]
    total: int
    page: int
    page_size: int


# ── Endpoints ───────────────────────────────────────────────────────

@router.get("", response_model=HistoryResponse)
async def get_history(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=200, description="Items per page"),
    role: Optional[str] = Query(None, description="Filter by role: user | assistant"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated global message history across all sessions.
    Supports optional filtering by role.
    """
    # Base query
    query = select(Message).join(DBSession, Message.session_id == DBSession.id)

    if role and role in ("user", "assistant", "system"):
        query = query.where(Message.role == role)

    # Get total count
    count_query = select(func.count()).select_from(Message)
    if role and role in ("user", "assistant", "system"):
        count_query = count_query.where(Message.role == role)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination and ordering
    query = (
        query
        .order_by(Message.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    result = await db.execute(query)
    messages = result.scalars().all()

    # Fetch session titles for each message
    session_ids = {m.session_id for m in messages}
    session_titles = {}
    if session_ids:
        sessions_result = await db.execute(
            select(DBSession).where(DBSession.id.in_(session_ids))
        )
        for s in sessions_result.scalars().all():
            session_titles[s.id] = s.title

    history_messages = [
        HistoryMessage(
            id=m.id,
            session_id=m.session_id,
            session_title=session_titles.get(m.session_id, "Unknown"),
            role=m.role,
            content=m.content,
            created_at=m.created_at,
        )
        for m in messages
    ]

    return HistoryResponse(
        messages=history_messages,
        total=total,
        page=page,
        page_size=page_size,
    )
