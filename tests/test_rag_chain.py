"""Tests for the RAG chain (app/rag_chain.py) — Ollama is mocked."""

from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document


def _make_mock_doc(content: str, source: str = "test.pdf", page: int = 1) -> Document:
    """Helper to create a Document with typical compliance metadata."""
    return Document(
        page_content=content,
        metadata={"source_file": source, "page": page},
    )


class TestBuildRagChain:
    def test_chain_returns_answer_and_sources(self) -> None:
        """Chain must return a dict with 'answer' and 'sources' keys."""
        mock_docs = [
            _make_mock_doc(
                "PAN must be rendered unreadable using strong cryptography such as AES-256.",
                source="pci_dss.pdf",
                page=5,
            ),
            _make_mock_doc(
                "Sensitive Authentication Data must not be stored after authorisation.",
                source="pci_dss.pdf",
                page=6,
            ),
        ]

        # Mock vectorstore retriever
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = mock_docs

        mock_vectorstore = MagicMock()
        mock_vectorstore.as_retriever.return_value = mock_retriever

        # Mock LLM response
        mock_llm_response = MagicMock()
        mock_llm_response.content = (
            "PAN data must be rendered unreadable using strong cryptography (e.g. AES-256)."
        )

        with patch("app.rag_chain.ChatOllama") as MockOllama:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            MockOllama.return_value = mock_llm

            from app.rag_chain import build_rag_chain, ask

            chain = build_rag_chain(mock_vectorstore)
            result = ask(chain, "What are PCI-DSS requirements for storing PAN?")

        assert isinstance(result, dict)
        assert "answer" in result
        assert "sources" in result
        assert isinstance(result["sources"], list)

    def test_chain_sources_match_documents(self) -> None:
        """Sources in the result should reference the document metadata."""
        mock_docs = [
            _make_mock_doc("Tokenisation is required for card-on-file.", "rbi.pdf", 3),
        ]

        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = mock_docs
        mock_vectorstore = MagicMock()
        mock_vectorstore.as_retriever.return_value = mock_retriever

        mock_llm_response = MagicMock()
        mock_llm_response.content = "Tokenisation is required."

        with patch("app.rag_chain.ChatOllama") as MockOllama:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            MockOllama.return_value = mock_llm

            from app.rag_chain import build_rag_chain, ask

            chain = build_rag_chain(mock_vectorstore)
            result = ask(chain, "What does RBI say about card-on-file?")

        assert any("rbi.pdf" in src for src in result["sources"])

    def test_chain_called_with_question(self) -> None:
        """The retriever must be invoked with the exact question string."""
        question = "How often should vulnerability scans be performed?"
        mock_docs = [_make_mock_doc("Scans must be done quarterly.", "pci.pdf", 10)]

        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = mock_docs
        mock_vectorstore = MagicMock()
        mock_vectorstore.as_retriever.return_value = mock_retriever

        mock_llm_response = MagicMock()
        mock_llm_response.content = "At least every three months."

        with patch("app.rag_chain.ChatOllama") as MockOllama:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            MockOllama.return_value = mock_llm

            from app.rag_chain import build_rag_chain, ask

            chain = build_rag_chain(mock_vectorstore)
            ask(chain, question)

        mock_retriever.invoke.assert_called_once_with(question)
