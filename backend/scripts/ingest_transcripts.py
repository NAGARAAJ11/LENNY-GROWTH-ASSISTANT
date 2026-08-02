"""
CLI script to ingest Lenny's Podcast transcripts into ChromaDB.
Usage: cd backend && python -m scripts.ingest_transcripts
"""

import sys
import time
import logging
import argparse

# Add parent to path for imports
sys.path.insert(0, ".")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Ingest Lenny's Podcast transcripts into ChromaDB"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-ingestion even if data already exists",
    )
    args = parser.parse_args()

    logger.info("🚀 Starting Lenny's Podcast transcript ingestion...")
    start = time.time()

    from app.rag.ingest import ingest_all
    ingest_all(force=args.force)

    elapsed = time.time() - start
    logger.info(f"⏱️  Completed in {elapsed:.1f} seconds.")


if __name__ == "__main__":
    main()
