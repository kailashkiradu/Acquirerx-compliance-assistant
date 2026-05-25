"""FAISS vector store: build, persist, load, and search."""

import time
from pathlib import Path
from typing import List, Tuple

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

from app.config import EMBEDDING_MODEL, INDEX_DIR, TOP_K


def _get_embeddings(model_name: str = EMBEDDING_MODEL) -> HuggingFaceEmbeddings:
    """Return a cached HuggingFaceEmbeddings instance."""
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def build_index(
    chunks: List[Document],
    index_dir: Path = INDEX_DIR,
    embedding_model: str = EMBEDDING_MODEL,
) -> FAISS:
    """Embed *chunks* and persist a FAISS index to *index_dir*."""
    print(f"Loading embedding model: {embedding_model} ...")
    embeddings = _get_embeddings(embedding_model)

    print(f"Embedding {len(chunks)} chunks (this may take a minute) ...")
    t0 = time.time()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    elapsed = time.time() - t0
    print(f"Embedding complete in {elapsed:.1f}s")

    index_dir.mkdir(parents=True, exist_ok=True)
    vectorstore.save_local(str(index_dir))
    print(f"FAISS index saved to: {index_dir}")

    return vectorstore


def load_index(
    index_dir: Path = INDEX_DIR,
    embedding_model: str = EMBEDDING_MODEL,
) -> FAISS:
    """Load a previously persisted FAISS index from *index_dir*."""
    if not (index_dir / "index.faiss").exists():
        raise FileNotFoundError(
            f"No FAISS index found at {index_dir}. Run `python -m scripts.ingest` first."
        )

    embeddings = _get_embeddings(embedding_model)
    vectorstore = FAISS.load_local(
        str(index_dir),
        embeddings,
        allow_dangerous_deserialization=True,
    )
    print(f"FAISS index loaded from: {index_dir}")
    return vectorstore


def similarity_search(
    vectorstore: FAISS,
    query: str,
    k: int = TOP_K,
) -> List[Tuple[Document, float]]:
    """Return the top-*k* most similar documents and their similarity scores."""
    return vectorstore.similarity_search_with_score(query, k=k)
