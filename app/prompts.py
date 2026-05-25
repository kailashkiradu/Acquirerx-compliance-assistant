"""Prompt templates for the compliance RAG chain."""

from langchain_core.prompts import ChatPromptTemplate

# ── Standard answer prompt ────────────────────────────────────────────────────
COMPLIANCE_PROMPT = ChatPromptTemplate.from_template(
    """You are a payments-compliance assistant. Answer the user's question using ONLY \
the context provided below. If the answer is not in the context, say \
"I don't have enough information in the provided documents to answer this." \
Do not make up information.

Context:
{context}

Question:
{question}

Answer:"""
)

# ── Structured JSON output prompt ─────────────────────────────────────────────
STRUCTURED_PROMPT = ChatPromptTemplate.from_template(
    """You are a payments-compliance assistant. Answer the user's question using ONLY \
the context provided below. If the answer is not in the context, say \
"I don't have enough information in the provided documents to answer this." \
Do not make up information.

Return your response as valid JSON with exactly two keys:
- "answer": a string containing your answer
- "sources": a list of source document names you used

Context:
{context}

Question:
{question}

JSON Response:"""
)
