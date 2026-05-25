"""
Download sample compliance PDFs into data/pdfs/.

If a remote URL is unreachable the script falls back to generating a small
synthetic compliance document using reportlab so the pipeline always has
something to ingest.

Run with:  python -m scripts.download_pdfs
"""

import sys
import textwrap
from pathlib import Path

import requests

from app.config import PDF_DIR

# ── Download targets ──────────────────────────────────────────────────────────

DOWNLOADS = [
    {
        "name": "pci_dss_v4_quick_reference.pdf",
        "urls": [
            # Primary — PCI SSC public quick-reference guide
            "https://docs-prv.pcisecuritystandards.org/PCI%20DSS/Standard/PCI-DSS-v4-0-Quick-Reference-Guide.pdf",
            # Secondary fallback
            "https://www.pcisecuritystandards.org/documents/PCI-DSS-v4-0-Quick-Reference-Guide.pdf",
        ],
        "description": "PCI-DSS v4.0 Quick Reference Guide",
    },
    {
        "name": "rbi_digital_payment_security.pdf",
        "urls": [
            "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/MD_DPSS_8B7DBCA1D5B04F8A8B31C16C8D79B0C8.PDF",
            "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11802",
        ],
        "description": "RBI Master Direction on Digital Payment Security",
    },
]

TIMEOUT = 30  # seconds per request


# ── Helpers ───────────────────────────────────────────────────────────────────

def _try_download(dest: Path, urls: list[str], description: str) -> bool:
    """Attempt each URL in turn; return True on first success."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; AcquirerX-Compliance-Bot/1.0; "
            "+https://github.com/acquirerx)"
        )
    }
    for url in urls:
        try:
            print(f"  Trying: {url}")
            resp = requests.get(url, timeout=TIMEOUT, headers=headers, stream=True)
            resp.raise_for_status()

            content_type = resp.headers.get("Content-Type", "")
            if "pdf" not in content_type.lower() and not url.lower().endswith(".pdf"):
                print(f"  Warning: unexpected Content-Type '{content_type}' — skipping.")
                continue

            dest.write_bytes(resp.content)
            size_kb = dest.stat().st_size // 1024
            print(f"  Saved {dest.name} ({size_kb} KB)")
            return True

        except requests.RequestException as exc:
            print(f"  Failed ({exc})")

    return False


def _generate_fallback_pdf(dest: Path) -> None:
    """Create a minimal synthetic compliance PDF using reportlab."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.pdfgen import canvas
    except ImportError:
        print("  reportlab not installed — writing plain-text .pdf placeholder.")
        dest.write_text(
            "Sample Compliance Document\n\n"
            "PCI-DSS Requirement 3: Protect stored cardholder data.\n"
            "Sensitive Authentication Data (SAD) must not be stored after authorisation.\n"
            "PAN must be rendered unreadable (e.g., via strong cryptography).\n\n"
            "RBI Digital Payment Security:\n"
            "Multi-factor authentication is mandatory for all digital payment transactions.\n"
            "Tokenisation of card data is required for card-on-file merchants.\n"
        )
        return

    c = canvas.Canvas(str(dest), pagesize=LETTER)
    width, height = LETTER
    y = height - 60

    def write_line(text: str, size: int = 11, bold: bool = False) -> None:
        nonlocal y
        font = "Helvetica-Bold" if bold else "Helvetica"
        c.setFont(font, size)
        c.drawString(60, y, text)
        y -= size + 6

    write_line("AcquirerX Compliance Assistant — Sample Document", 14, bold=True)
    write_line("(Auto-generated fallback — replace with real compliance PDFs)", 9)
    y -= 10

    sections = [
        ("PCI-DSS Key Requirements (v4.0)", [
            "Req 3: Protect stored account data. Do not store SAD after authorisation.",
            "Req 4: Protect cardholder data in transit with strong cryptography (TLS 1.2+).",
            "Req 6: Develop and maintain secure systems and software.",
            "Req 7: Restrict access to system components and cardholder data by business need.",
            "Req 8: Identify users and authenticate access to system components.",
            "Req 10: Log and monitor all access to system components and cardholder data.",
            "Req 11: Test security of systems and networks regularly.",
            "Vulnerability scans must be performed at least every three months.",
            "Penetration testing must be performed at least once every 12 months.",
        ]),
        ("RBI Digital Payment Security Master Direction", [
            "Multi-factor authentication is mandatory for all digital payment transactions.",
            "Card tokenisation is required for all card-on-file storage by merchants.",
            "Transaction monitoring systems must flag anomalous patterns in real time.",
            "Customer grievance redressal mechanism must be available 24x7.",
            "Banks must conduct cyber security audits at least annually.",
            "Sensitive customer data must be encrypted at rest and in transit.",
            "Incident reporting to RBI required within 2-6 hours of discovery.",
        ]),
    ]

    for heading, bullets in sections:
        y -= 8
        write_line(heading, 12, bold=True)
        y -= 4
        for bullet in bullets:
            for line in textwrap.wrap(bullet, width=90):
                write_line(f"  • {line}", 10)

    c.save()
    size_kb = dest.stat().st_size // 1024
    print(f"  Generated fallback PDF: {dest.name} ({size_kb} KB)")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    """Download compliance PDFs; fall back to synthetic document if needed."""
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Target directory: {PDF_DIR.resolve()}\n")

    ready = 0
    fallback_used = False

    for target in DOWNLOADS:
        dest = PDF_DIR / target["name"]
        print(f"Fetching: {target['description']}")

        if dest.exists():
            print(f"  Already exists ({dest.stat().st_size // 1024} KB) — skipping.")
            ready += 1
            continue

        success = _try_download(dest, target["urls"], target["description"])
        if success:
            ready += 1
        else:
            print(f"  All URLs failed for '{target['description']}'.")

    # Always ensure at least one document is present
    fallback_path = PDF_DIR / "sample_compliance.pdf"
    if ready == 0 and not fallback_path.exists():
        print("\nNo PDFs downloaded — generating fallback document ...")
        _generate_fallback_pdf(fallback_path)
        ready += 1
        fallback_used = True
    elif fallback_path.exists():
        ready += 1  # count it if already there

    print(f"\n{'=' * 50}")
    print(f"PDFs ready: {ready}")
    if fallback_used:
        print("Note: only the synthetic fallback document is present.")
        print("      Add real compliance PDFs to data/pdfs/ for better results.")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
