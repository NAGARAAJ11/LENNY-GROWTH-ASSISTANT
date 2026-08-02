"""
Documents Router — Transcript ingestion status and upload placeholder.

Provides endpoints to check ingested document stats and a placeholder
for future document upload functionality.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


# ── Schemas ─────────────────────────────────────────────────────────

class DocumentStats(BaseModel):
    total_chunks: int
    collection_name: str
    status: str


class DocumentInfo(BaseModel):
    title: str
    guest: str
    source_file: str
    chunk_count: int


class DocumentUploadPayload(BaseModel):
    filename: str
    content: str


# ── Endpoints ───────────────────────────────────────────────────────

@router.get("/stats", response_model=DocumentStats)
async def get_document_stats():
    """Get ChromaDB ingestion statistics."""
    try:
        from app.rag.ingest import get_collection, COLLECTION_NAME
        collection = get_collection()
        count = collection.count()
        return DocumentStats(
            total_chunks=count,
            collection_name=COLLECTION_NAME,
            status="ready" if count > 0 else "empty",
        )
    except Exception as e:
        logger.error(f"Failed to get document stats: {e}")
        return DocumentStats(
            total_chunks=0,
            collection_name="lenny_transcripts",
            status="unavailable",
        )


@router.get("", response_model=list[DocumentInfo])
async def list_documents():
    """List unique documents (episodes) in the vector store with chunk counts."""
    try:
        from app.rag.ingest import get_collection
        collection = get_collection()

        if collection.count() == 0:
            return []

        # Fetch all metadata to compute per-episode stats
        all_data = collection.get(include=["metadatas"])
        metadatas = all_data.get("metadatas", [])

        # Aggregate by source_file
        episode_map: dict[str, dict] = {}
        for meta in metadatas:
            src = meta.get("source_file", "unknown")
            if src not in episode_map:
                episode_map[src] = {
                    "title": meta.get("title", "Unknown Episode"),
                    "guest": meta.get("guest", "Unknown"),
                    "source_file": src,
                    "chunk_count": 0,
                }
            episode_map[src]["chunk_count"] += 1

        # Sort by title
        docs = sorted(episode_map.values(), key=lambda d: d["title"])
        return [DocumentInfo(**d) for d in docs]

    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        return []


@router.post("/upload")
async def upload_document(body: DocumentUploadPayload):
    """
    Upload a document for ingestion via JSON payload.

    Currently a placeholder that validates the upload. Future versions will
    ingest uploaded transcripts into the vector store.
    """
    if not body.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    allowed_extensions = {".md", ".txt", ".markdown"}
    ext = "." + body.filename.rsplit(".", 1)[-1].lower() if "." in body.filename else ""
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(allowed_extensions)}",
        )

    size_kb = len(body.content.encode('utf-8')) / 1024

    return {
        "status": "received",
        "filename": body.filename,
        "size_kb": round(size_kb, 1),
        "message": "Document received. Ingestion pipeline integration is planned for a future release.",
    }
