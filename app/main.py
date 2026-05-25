"""FastAPI application — compliance Q&A REST API."""

from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import OLLAMA_MODEL, OLLAMA_BASE_URL, TOP_K
from app.vectorstore import load_index
from app.rag_chain import build_rag_chain, ask as rag_ask


# ── Pydantic models ───────────────────────────────────────────────────────────

class QuestionRequest(BaseModel):
    question: str


class AnswerResponse(BaseModel):
    answer: str
    sources: List[str]


# ── Application state ─────────────────────────────────────────────────────────

_chain = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the FAISS index and build the RAG chain once at startup."""
    global _chain
    print("Loading FAISS index ...")
    vectorstore = load_index()
    print(f"Building RAG chain (model={OLLAMA_MODEL}) ...")
    _chain = build_rag_chain(vectorstore, model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, k=TOP_K)
    print("Ready.")
    yield
    _chain = None


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AcquirerX Compliance Assistant",
    description="RAG-powered Q&A over PCI-DSS and RBI compliance documents.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", summary="Health check")
async def root():
    """Return service status."""
    return {"status": "ok", "service": "AcquirerX Compliance Assistant"}


@app.post("/ask", response_model=AnswerResponse, summary="Ask a compliance question")
async def ask_question(request: QuestionRequest):
    """
    Accept a natural-language compliance question and return an answer
    grounded in the indexed documents, with source citations.
    """
    if _chain is None:
        raise HTTPException(status_code=503, detail="RAG chain not initialised.")

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question must not be empty.")

    result = rag_ask(_chain, request.question)
    return AnswerResponse(answer=result["answer"], sources=result["sources"])
