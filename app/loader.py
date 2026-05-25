"""PDF loading and text chunking utilities."""

import time
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.config import PDF_DIR, CHUNK_SIZE, CHUNK_OVERLAP


def load_pdfs(pdf_dir: Path = PDF_DIR) -> List[Document]:
    """Load all PDFs from *pdf_dir* and return raw LangChain Documents."""
    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDFs found in {pdf_dir}. Run scripts/download_pdfs.py first.")

    print(f"Found {len(pdf_files)} PDF file(s) in {pdf_dir}")
    all_docs: List[Document] = []

    for pdf_path in pdf_files:
        print(f"  Loading: {pdf_path.name} ...", end=" ", flush=True)
        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()
        # Enrich metadata with the source filename
        for doc in docs:
            doc.metadata["source_file"] = pdf_path.name
        all_docs.extend(docs)
        print(f"{len(docs)} page(s)")

    print(f"Total raw pages loaded: {len(all_docs)}")
    return all_docs


def chunk_documents(
    docs: List[Document],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[Document]:
    """Split documents into overlapping chunks using RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        add_start_index=True,
    )

    chunks = splitter.split_documents(docs)

    # Approximate token count (rough: 1 token ≈ 4 chars)
    total_chars = sum(len(c.page_content) for c in chunks)
    approx_tokens = total_chars // 4

    print(f"Chunking complete:")
    print(f"  Chunks     : {len(chunks)}")
    print(f"  Chunk size : {chunk_size} chars  |  overlap: {chunk_overlap} chars")
    print(f"  Approx tokens: ~{approx_tokens:,}")

    return chunks


def load_and_chunk(pdf_dir: Path = PDF_DIR) -> List[Document]:
    """Convenience wrapper: load PDFs then chunk them."""
    t0 = time.time()
    docs = load_pdfs(pdf_dir)
    chunks = chunk_documents(docs)
    elapsed = time.time() - t0
    print(f"Load + chunk completed in {elapsed:.1f}s")
    return chunks
