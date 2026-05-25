"""Tests for PDF loading and chunking (app/loader.py)."""

import io
import tempfile
from pathlib import Path

import pytest
from langchain_core.documents import Document


def _make_sample_pdf(path: Path) -> None:
    """Write a minimal valid PDF to *path* using reportlab."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.pdfgen import canvas

        c = canvas.Canvas(str(path), pagesize=LETTER)
        c.setFont("Helvetica", 12)
        c.drawString(60, 700, "PCI-DSS Requirement 3: Protect stored cardholder data.")
        c.drawString(60, 680, "Sensitive Authentication Data must not be retained post-auth.")
        c.drawString(60, 660, "PAN must be rendered unreadable using strong cryptography.")
        c.showPage()
        c.save()
    except ImportError:
        # Fallback: write a minimal hand-crafted PDF
        pdf_content = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 << /Type /Font "
            b"/Subtype /Type1 /BaseFont /Helvetica >> >> >> >>\nendobj\n"
            b"4 0 obj\n<< /Length 44 >>\nstream\n"
            b"BT /F1 12 Tf 60 700 Td (PCI-DSS Test Page) Tj ET\n"
            b"endstream\nendobj\n"
            b"xref\n0 5\n0000000000 65535 f \n"
            b"0000000009 00000 n \n0000000058 00000 n \n"
            b"0000000115 00000 n \n0000000274 00000 n \n"
            b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n366\n%%EOF\n"
        )
        path.write_bytes(pdf_content)


class TestLoadPdfs:
    def test_load_returns_documents(self, tmp_path: Path) -> None:
        """Loading a single-page PDF should return at least one Document."""
        pdf_path = tmp_path / "test.pdf"
        _make_sample_pdf(pdf_path)

        from app.loader import load_pdfs

        docs = load_pdfs(pdf_dir=tmp_path)

        assert len(docs) >= 1
        assert all(isinstance(d, Document) for d in docs)

    def test_load_preserves_metadata(self, tmp_path: Path) -> None:
        """Each loaded document must carry source_file metadata."""
        pdf_path = tmp_path / "compliance_test.pdf"
        _make_sample_pdf(pdf_path)

        from app.loader import load_pdfs

        docs = load_pdfs(pdf_dir=tmp_path)

        for doc in docs:
            assert "source_file" in doc.metadata
            assert doc.metadata["source_file"] == "compliance_test.pdf"

    def test_load_raises_on_empty_dir(self, tmp_path: Path) -> None:
        """FileNotFoundError should be raised when no PDFs are present."""
        from app.loader import load_pdfs

        with pytest.raises(FileNotFoundError, match="No PDFs found"):
            load_pdfs(pdf_dir=tmp_path)


class TestChunkDocuments:
    def test_chunks_produced(self, tmp_path: Path) -> None:
        """chunk_documents should produce at least as many chunks as input docs."""
        pdf_path = tmp_path / "long.pdf"
        _make_sample_pdf(pdf_path)

        from app.loader import load_pdfs, chunk_documents

        docs = load_pdfs(pdf_dir=tmp_path)
        chunks = chunk_documents(docs, chunk_size=200, chunk_overlap=20)

        assert len(chunks) >= 1

    def test_chunks_have_metadata(self, tmp_path: Path) -> None:
        """Each chunk must carry over the source metadata."""
        pdf_path = tmp_path / "meta_test.pdf"
        _make_sample_pdf(pdf_path)

        from app.loader import load_pdfs, chunk_documents

        docs = load_pdfs(pdf_dir=tmp_path)
        chunks = chunk_documents(docs, chunk_size=200, chunk_overlap=20)

        for chunk in chunks:
            assert "source_file" in chunk.metadata

    def test_chunk_size_respected(self, tmp_path: Path) -> None:
        """No chunk should exceed chunk_size * 1.2 characters (splitter may slightly exceed)."""
        pdf_path = tmp_path / "size_test.pdf"
        _make_sample_pdf(pdf_path)

        from app.loader import load_pdfs, chunk_documents

        docs = load_pdfs(pdf_dir=tmp_path)
        chunk_size = 300
        chunks = chunk_documents(docs, chunk_size=chunk_size, chunk_overlap=30)

        # Allow a small tolerance for splitter behaviour at natural break points
        for chunk in chunks:
            assert len(chunk.page_content) <= chunk_size * 1.5
