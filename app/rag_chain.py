"""LangChain LCEL RAG pipeline."""

import json
from typing import Any, Dict, List

from langchain_ollama import ChatOllama
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_community.vectorstores import FAISS

from app.config import OLLAMA_MODEL, OLLAMA_BASE_URL, TOP_K
from app.prompts import COMPLIANCE_PROMPT


def _format_docs(docs: List[Any]) -> str:
    """Concatenate retrieved document chunks into a single context string."""
    parts = []
    for doc in docs:
        source = doc.metadata.get("source_file", doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "?")
        parts.append(f"[Source: {source}, page {page}]\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def _extract_sources(docs: List[Any]) -> List[str]:
    """Pull unique source references from retrieved documents."""
    seen: set = set()
    sources: List[str] = []
    for doc in docs:
        src = doc.metadata.get("source_file", doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "?")
        label = f"{src} (page {page})"
        if label not in seen:
            seen.add(label)
            sources.append(label)
    return sources


def build_rag_chain(
    vectorstore: FAISS,
    model: str = OLLAMA_MODEL,
    base_url: str = OLLAMA_BASE_URL,
    k: int = TOP_K,
):
    """
    Build and return a LCEL RAG chain.

    The chain accepts {"question": str} and returns {"answer": str, "sources": list[str]}.
    """
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    llm = ChatOllama(model=model, base_url=base_url, temperature=0)

    def retrieve_and_answer(inputs: Dict[str, Any]) -> Dict[str, Any]:
        question = inputs["question"]
        docs = retriever.invoke(question)
        context = _format_docs(docs)
        sources = _extract_sources(docs)

        prompt_value = COMPLIANCE_PROMPT.invoke({"context": context, "question": question})
        response = llm.invoke(prompt_value)
        answer = StrOutputParser().invoke(response)

        return {"answer": answer, "sources": sources}

    return RunnableLambda(retrieve_and_answer)


def ask(chain: Any, question: str) -> Dict[str, Any]:
    """Invoke *chain* with *question* and return the response dict."""
    return chain.invoke({"question": question})
