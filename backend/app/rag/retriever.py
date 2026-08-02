"""
RAG Retriever — Semantic search over Lenny's Podcast transcripts in ChromaDB.
"""

import logging
from typing import Optional

from app.rag.ingest import get_collection

logger = logging.getLogger(__name__)


def retrieve(
    query: str,
    n_results: int = 8,
    guest_filter: Optional[str] = None,
) -> list[dict]:
    """
    Semantic search against the transcript vector store.

    Returns a list of dicts with:
      - content: the text chunk
      - title: episode title
      - guest: guest name
      - source_file: original filename
      - distance: similarity distance (lower = more similar)
    """
    collection = get_collection()

    if collection.count() == 0:
        logger.warning("ChromaDB collection is empty. Run ingestion first.")
        return []

    # Build optional metadata filter
    where_filter = None
    if guest_filter:
        where_filter = {"guest": {"$contains": guest_filter}}

    try:
        results = collection.query(
            query_texts=[query],
            n_results=min(n_results, collection.count()),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        logger.error(f"ChromaDB query error: {e}")
        return []

    # Flatten results
    chunks = []
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc, meta, dist in zip(documents, metadatas, distances):
        chunks.append({
            "content": doc,
            "title": meta.get("title", "Unknown Episode"),
            "guest": meta.get("guest", "Unknown"),
            "source_file": meta.get("source_file", ""),
            "topics": meta.get("topics", ""),
            "distance": dist,
        })

    return chunks


def format_context(chunks: list[dict]) -> str:
    """
    Format retrieved chunks into a context string for the LLM prompt.
    Includes source attribution for each chunk.
    """
    if not chunks:
        return "No relevant transcript content found."

    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        source = f"[{chunk['title']} — {chunk['guest']}]"
        context_parts.append(f"--- Source {i}: {source} ---\n{chunk['content']}")

    return "\n\n".join(context_parts)


def get_source_citations(chunks: list[dict]) -> list[str]:
    """Extract unique source citations from chunks."""
    seen = set()
    citations = []
    for chunk in chunks:
        cite = f"{chunk['title']} — {chunk['guest']}"
        if cite not in seen:
            seen.add(cite)
            citations.append(cite)
    return citations
