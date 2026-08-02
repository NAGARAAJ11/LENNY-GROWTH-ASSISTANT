"""
Lenny Growth Assistant — FastAPI Application

Main entry point. Mounts all routers, initializes database and ChromaDB,
and configures CORS for frontend communication.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db, close_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle events."""
    logger.info("🚀 Starting Lenny Growth Assistant...")
    settings = get_settings()

    # Initialize database tables
    await init_db()
    logger.info(f"📦 Database ready ({settings.DATABASE_URL.split('///')[0]})")

    # Check ChromaDB
    try:
        from app.rag.ingest import get_collection
        collection = get_collection()
        count = collection.count()
        logger.info(f"🔍 ChromaDB ready — {count} transcript chunks indexed")
        if count == 0:
            logger.warning(
                "⚠️  No transcripts indexed! Run: "
                "cd backend && python -m scripts.ingest_transcripts"
            )
    except Exception as e:
        logger.warning(f"⚠️  ChromaDB not ready: {e}")

    logger.info("✅ Backend ready!")
    yield

    # Shutdown
    await close_db()
    logger.info("👋 Shutdown complete.")


# ── App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="Lenny Growth Assistant",
    description="AI-powered Q&A and content generation from Lenny's Podcast",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS Middleware ───────────────────────────────────────────────────
from fastapi.middleware.cors import CORSMiddleware

allow_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://localhost:5176",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Mount Routers ───────────────────────────────────────────────────

from app.routers.sessions import router as sessions_router
from app.routers.chat import router as chat_router
from app.routers.config import router as config_router
from app.routers.artifacts import router as artifacts_router
from app.routers.documents import router as documents_router
from app.routers.history import router as history_router

app.include_router(sessions_router)
app.include_router(chat_router)
app.include_router(config_router)
app.include_router(artifacts_router)
app.include_router(documents_router)
app.include_router(history_router)


# ── Health Check ────────────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    settings = get_settings()

    # Check Ollama
    ollama_status = "unknown"
    try:
        import httpx
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            ollama_status = "connected" if resp.status_code == 200 else "error"
    except Exception:
        ollama_status = "unavailable"

    # Check ChromaDB
    chroma_count = 0
    try:
        from app.rag.ingest import get_collection
        chroma_count = get_collection().count()
    except Exception:
        pass

    return {
        "status": "healthy",
        "ollama": ollama_status,
        "chroma_documents": chroma_count,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.OLLAMA_MODEL,
    }
