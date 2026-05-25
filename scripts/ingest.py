"""
Ingest all PDFs in data/pdfs/ into a FAISS vector index.

Run with:  python -m scripts.ingest
"""

import sys
import time

from app.config import PDF_DIR, INDEX_DIR
from app.loader import load_and_chunk
from app.vectorstore import build_index


def main() -> None:
    """Load, chunk, embed, and persist the FAISS index."""
    print("=" * 55)
    print("AcquirerX Compliance Assistant — Document Ingestion")
    print("=" * 55)
    print(f"PDF directory : {PDF_DIR.resolve()}")
    print(f"Index directory: {INDEX_DIR.resolve()}")
    print()

    t_start = time.time()

    # 1. Load and chunk
    try:
        chunks = load_and_chunk(PDF_DIR)
    except FileNotFoundError as exc:
        print(f"\nError: {exc}")
        print("Run `python -m scripts.download_pdfs` first.")
        sys.exit(1)

    print()

    # 2. Embed and index
    vectorstore = build_index(chunks, INDEX_DIR)

    elapsed = time.time() - t_start
    print()
    print("=" * 55)
    print(f"Ingestion complete in {elapsed:.1f}s")
    print(f"  Documents indexed : {len(chunks)}")
    print(f"  Index location    : {INDEX_DIR.resolve()}")
    print()
    print("Next step: uvicorn app.main:app --reload")
    print("=" * 55)


if __name__ == "__main__":
    main()
