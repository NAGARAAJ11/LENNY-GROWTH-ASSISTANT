"""
RAG Ingestion — Clone Lenny's Podcast transcripts and build ChromaDB vector store.

Parses markdown files with YAML frontmatter, chunks them,
embeds with sentence-transformers, and persists to ChromaDB.
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings

logger = logging.getLogger(__name__)

TRANSCRIPTS_DIR = Path("transcripts")
REPO_URL = "https://github.com/ChatPRD/lennys-podcast-transcripts.git"
COLLECTION_NAME = "lenny_transcripts"


def clone_transcripts_repo():
    """Clone the transcripts repo if not already present."""
    if TRANSCRIPTS_DIR.exists() and any(TRANSCRIPTS_DIR.iterdir()):
        logger.info("Transcripts repo already cloned.")
        return

    logger.info(f"Cloning {REPO_URL} ...")
    try:
        import git
        git.Repo.clone_from(REPO_URL, str(TRANSCRIPTS_DIR))
        logger.info("Clone complete.")
    except Exception as e:
        logger.error(f"Failed to clone repo: {e}")
        raise


def parse_transcript(filepath: Path) -> Optional[dict]:
    """
    Parse a markdown transcript file.
    Extracts frontmatter metadata and body content.
    """
    try:
        import frontmatter
        post = frontmatter.load(str(filepath))
        metadata = dict(post.metadata)
        content = post.content.strip()

        if not content or len(content) < 100:
            return None

        source_name = str(filepath.name)
        return {
            "title": metadata.get("title", filepath.stem),
            "guest": metadata.get("guest", metadata.get("author", "Unknown")),
            "date": str(metadata.get("date", "")),
            "topics": str(metadata.get("topics", metadata.get("tags", ""))),
            "source_file": source_name,
            "content": content,
        }
    except Exception as e:
        # If no frontmatter, treat entire file as content
        try:
            text = filepath.read_text(encoding="utf-8", errors="replace")
            if len(text) < 100:
                return None

            # Try to extract title from first heading
            title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
            title = title_match.group(1) if title_match else filepath.stem

            return {
                "title": title,
                "guest": "Unknown",
                "date": "",
                "topics": "",
                "source_file": str(filepath.name),
                "content": text,
            }
        except Exception as e2:
            logger.warning(f"Skipping {filepath}: {e2}")
            return None


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks."""
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        return splitter.split_text(text)
    except ImportError:
        # Fallback: simple chunking
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start = end - overlap
        return chunks


def get_chroma_client():
    """Get or create ChromaDB client."""
    settings = get_settings()
    return chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)


def get_collection():
    """Get or create the transcript collection."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def ingest_all(force: bool = False):
    """
    Full ingestion pipeline:
    1. Clone repo
    2. Parse transcripts
    3. Chunk text
    4. Embed and store in ChromaDB
    """
    from tqdm import tqdm

    # Try cloning if needed
    try:
        clone_transcripts_repo()
    except Exception as e:
        logger.warning(f"Could not clone repository: {e}. Checking local transcript directories...")

    # Find all markdown files in transcripts and agent_transcripts
    md_files = []
    search_dirs = [TRANSCRIPTS_DIR, Path("agent_transcripts"), Path("../agent_transcripts")]
    for d in search_dirs:
        if d.exists():
            found = list(d.rglob("*.md"))
            md_files.extend([f for f in found if f.name.lower() != "readme.md"])

    if not md_files:
        logger.warning("No transcript files found!")
        return

    settings = get_settings()
    if settings.MAX_EPISODES_TO_INGEST and settings.MAX_EPISODES_TO_INGEST > 0:
        logger.info(f"Limiting ingestion to {settings.MAX_EPISODES_TO_INGEST} episodes (configured via MAX_EPISODES_TO_INGEST)")
        md_files = md_files[:settings.MAX_EPISODES_TO_INGEST]

    logger.info(f"Found {len(md_files)} transcript files to parse.")

    if force:
        try:
            client = get_chroma_client()
            client.delete_collection(COLLECTION_NAME)
            logger.info("Deleted existing collection to force fresh ingestion.")
        except Exception as e:
            logger.warning(f"Could not delete collection: {e}")

    collection = get_collection()

    # Check existing documents
    existing_count = collection.count()
    if existing_count > 0 and not force:
        logger.info(
            f"Collection already has {existing_count} documents. "
            "Use --force to re-ingest."
        )
        return

    all_documents = []
    all_metadatas = []
    all_ids = []

    for file_idx, filepath in enumerate(tqdm(md_files, desc="Parsing transcripts")):
        parsed = parse_transcript(filepath)
        if not parsed:
            continue

        chunks = chunk_text(parsed["content"])

        for i, chunk in enumerate(chunks):
            doc_id = f"{filepath.stem}_{file_idx}::chunk_{i}"
            all_documents.append(chunk)
            all_metadatas.append({
                "title": parsed["title"],
                "guest": parsed["guest"],
                "date": parsed["date"],
                "topics": parsed["topics"],
                "source_file": parsed["source_file"],
                "chunk_index": i,
            })
            all_ids.append(doc_id)

    if not all_documents:
        logger.warning("No documents to ingest!")
        return

    # Batch upsert (ChromaDB has a batch limit)
    batch_size = 500
    for i in tqdm(
        range(0, len(all_documents), batch_size),
        desc="Embedding & storing",
    ):
        end = min(i + batch_size, len(all_documents))
        collection.upsert(
            documents=all_documents[i:end],
            metadatas=all_metadatas[i:end],
            ids=all_ids[i:end],
        )

    logger.info(
        f"✅ Ingestion complete! "
        f"{len(md_files)} files → {len(all_documents)} chunks stored."
    )
