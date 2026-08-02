"""
Artifacts Router — Standalone CRUD for artifacts.

Provides endpoints to create, list, and retrieve artifacts
independent of the chat stream (e.g., for bookmarking or sharing).
"""

import uuid
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, Artifact, Message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"])


# ── Schemas ─────────────────────────────────────────────────────────

class ArtifactCreate(BaseModel):
    message_id: Optional[str] = None
    type: str = "markdown"  # markdown | html | code
    title: str = "Untitled"
    content: str
    language: Optional[str] = None


class ArtifactOut(BaseModel):
    id: str
    message_id: Optional[str] = None
    type: str
    title: str
    content: str
    language: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Endpoints ───────────────────────────────────────────────────────

@router.post("", response_model=ArtifactOut, status_code=201)
async def create_artifact(
    body: ArtifactCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a standalone artifact."""
    # Validate message_id if provided
    if body.message_id:
        result = await db.execute(
            select(Message).where(Message.id == body.message_id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Message not found")

    artifact = Artifact(
        id=str(uuid.uuid4()),
        message_id=body.message_id,
        type=body.type,
        title=body.title,
        content=body.content,
        language=body.language,
    )
    db.add(artifact)
    await db.flush()
    await db.refresh(artifact)
    return artifact


@router.get("/{artifact_id}", response_model=ArtifactOut)
async def get_artifact(artifact_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single artifact by ID."""
    result = await db.execute(
        select(Artifact).where(Artifact.id == artifact_id)
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return artifact
