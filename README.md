# AcquirerX Compliance Assistant

A **RAG-powered natural-language assistant** for PCI-DSS and RBI payment compliance documents — built as a portfolio project demonstrating end-to-end Retrieval-Augmented Generation skills.

Ask plain English questions like *"What are the PCI-DSS requirements for storing PAN data?"* and get grounded, citation-backed answers from real compliance PDFs — all running fully locally on your laptop with no API costs.

---

## Table of Contents

1. [Architecture](#architecture)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Prerequisites](#prerequisites)
5. [Setup — Quick Start](#setup--quick-start)
6. [Running the API](#running-the-api)
7. [API Usage Examples](#api-usage-examples)
8. [Running the Demo Notebook](#running-the-demo-notebook)
9. [Running Tests](#running-tests)
10. [Configuration](#configuration)
11. [Troubleshooting](#troubleshooting)
12. [Key Design Decisions](#key-design-decisions)
13. [What This Project Demonstrates](#what-this-project-demonstrates)
14. [Scaling Considerations](#scaling-to-100k-documents)
15. [Integrating into AcquirerX](#integrating-into-acquirerx)

---

## Architecture

```
User question
     │
     ▼
┌──────────────┐     ┌───────────────────────────────────────────────┐
│  FastAPI      │────►│                RAG Pipeline                   │
│  POST /ask    │     │                                               │
└──────────────┘     │  1. Embed question (all-MiniLM-L6-v2, 384-dim)│
                     │  2. FAISS similarity search  → top-4 chunks    │
                     │  3. Stuff chunks into prompt template          │
                     │  4. ChatOllama (llama3.2:3b, temp=0)           │
                     │  5. Return answer + source citations           │
                     └───────────────────────────────────────────────┘
                                         │
                     ┌───────────────────┴───────────────────┐
                     │            Offline Indexing            │
                     │                                        │
                     │  PDFs → PyPDFLoader → RecursiveChar    │
                     │  Splitter (1000/200) → HuggingFace     │
                     │  Embeddings → FAISS index (persisted)  │
                     └────────────────────────────────────────┘
```

---

## Tech Stack

| Layer            | Technology                                              |
|------------------|---------------------------------------------------------|
| LLM              | Ollama `llama3.2:3b` (fully local)                      |
| Orchestration    | LangChain LCEL (`langchain` + `langchain-ollama`)       |
| Embeddings       | `sentence-transformers/all-MiniLM-L6-v2` (384-dim)      |
| Vector store     | FAISS (`faiss-cpu`, in-process)                         |
| PDF parsing      | PyPDF + PDFPlumber                                      |
| API framework    | FastAPI + Uvicorn                                       |
| Config           | python-dotenv                                           |
| Tests            | pytest                                                  |
| Demo             | Jupyter notebook                                        |

---

## Project Structure

```
acquirerx-compliance-assistant/
├── README.md                # You are here
├── requirements.txt         # All Python dependencies (pinned)
├── .env.example             # Environment-variable template
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── config.py            # Central env-driven config
│   ├── loader.py            # PDF loading + RecursiveCharacterTextSplitter
│   ├── vectorstore.py       # FAISS index build / load / search
│   ├── rag_chain.py         # LangChain LCEL RAG pipeline
│   ├── main.py              # FastAPI app (POST /ask, GET /)
│   └── prompts.py           # Prompt templates (standard + structured JSON)
├── data/
│   ├── pdfs/                # Source compliance PDFs go here
│   │   └── README.md
│   └── faiss_index/         # Persisted FAISS index (built by ingest.py)
├── scripts/
│   ├── download_pdfs.py     # Fetch sample PDFs (with reportlab fallback)
│   └── ingest.py            # Build FAISS index from PDFs
├── tests/
│   ├── test_loader.py       # PDF loading + chunking tests
│   └── test_rag_chain.py    # RAG chain tests (Ollama mocked)
└── notebooks/
    └── demo.ipynb           # Interactive demo notebook
```

---

## Prerequisites

You need the following installed **before** running the project:

| Requirement       | Version          | Where to get it                              |
|-------------------|------------------|----------------------------------------------|
| Python            | 3.10 or newer    | https://www.python.org/downloads/            |
| Ollama            | latest           | https://ollama.com (Windows / Mac / Linux)   |
| Git               | any              | https://git-scm.com                          |
| Disk space        | ~3 GB free       | Mostly for the LLM model + embedding model   |
| RAM               | 8 GB minimum     | 16 GB recommended for smoother LLM inference |

> **Why Ollama?** The project runs the LLM completely locally — no OpenAI / Anthropic API keys required, no data leaves your machine. Important for handling compliance documents that may be sensitive.

---

## Setup — Quick Start

### Step 1 — Clone the repository

```bash
git clone https://github.com/kailashkiradu/Acquirerx-compliance-assistant.git
cd Acquirerx-compliance-assistant
```

### Step 2 — Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

### Step 3 — Install Python dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

> First install takes 5–10 minutes — `sentence-transformers` and `faiss-cpu` are large.

### Step 4 — Install Ollama and pull the LLM

1. Download and install Ollama from https://ollama.com
2. Open a new terminal and pull the model:

```bash
ollama pull llama3.2:3b
```

3. Start the Ollama server (keep this terminal open):

```bash
ollama serve
```

> On Windows, Ollama usually starts automatically as a background service after install — you can skip `ollama serve`.

### Step 5 — Copy the environment file (optional but recommended)

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Edit `.env` if you want to override defaults (model name, top-k, etc.).

### Step 6 — Download compliance PDFs

```bash
python -m scripts.download_pdfs
```

This will:
- Try to download PCI-DSS and RBI public compliance PDFs.
- If the URLs are unreachable, it falls back to a synthetic compliance PDF generated with reportlab.
- Either way, you'll end up with usable content in `data/pdfs/`.

> **Tip:** For best results, manually drop your own compliance PDFs into `data/pdfs/` before running ingest.

### Step 7 — Build the FAISS vector index

```bash
python -m scripts.ingest
```

This will:
- Load every PDF in `data/pdfs/`
- Split text into ~1000-char overlapping chunks
- Embed each chunk with `all-MiniLM-L6-v2`
- Save the FAISS index to `data/faiss_index/`

Typical timing: ~30 seconds for a small set of PDFs, scaling linearly with document size.

---

## Running the API

Make sure Ollama is running, then:

```bash
uvicorn app.main:app --reload
```

The API is now live at **http://localhost:8000**.

| Endpoint            | Description                                        |
|---------------------|----------------------------------------------------|
| `GET  /`            | Health check                                       |
| `POST /ask`         | Ask a compliance question                          |
| `GET  /docs`        | Auto-generated Swagger UI                          |
| `GET  /redoc`       | Auto-generated ReDoc UI                            |

---

## API Usage Examples

### Health check

```bash
curl http://localhost:8000/
```

```json
{"status": "ok", "service": "AcquirerX Compliance Assistant"}
```

### Ask a question (curl)

```bash
curl -X POST http://localhost:8000/ask ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"What are the PCI-DSS requirements for storing PAN data?\"}"
```

> On Windows PowerShell, use:
> ```powershell
> Invoke-RestMethod -Method Post -Uri http://localhost:8000/ask `
>   -ContentType 'application/json' `
>   -Body '{"question":"What are the PCI-DSS requirements for storing PAN data?"}'
> ```

### Sample response

```json
{
  "answer": "PCI-DSS Requirement 3 mandates that stored PAN data must be rendered unreadable using strong cryptography such as AES-256. Sensitive Authentication Data (SAD) must not be stored after authorisation...",
  "sources": [
    "pci_dss_v4_quick_reference.pdf (page 12)",
    "pci_dss_v4_quick_reference.pdf (page 14)"
  ]
}
```

### Ask a question (Python)

```python
import requests

resp = requests.post(
    "http://localhost:8000/ask",
    json={"question": "How often should vulnerability scans be performed?"},
)
print(resp.json())
```

---

## Running the Demo Notebook

```bash
jupyter notebook notebooks/demo.ipynb
```

The notebook walks through:
1. Loading the FAISS index
2. Inspecting index stats (chunk count, embedding dimensionality)
3. Building the RAG chain
4. Asking 5 sample compliance questions
5. Viewing retrieved source chunks for debugging

Great for showing in interviews.

---

## Running Tests

```bash
pytest tests/ -v
```

The test suite:
- `test_loader.py` — loads a real generated PDF, verifies chunking + metadata preservation
- `test_rag_chain.py` — mocks Ollama, verifies the LCEL chain assembles + returns the expected shape

> Tests do **not** require Ollama running.

---

## Configuration

All configuration lives in `.env` (copy from `.env.example`). Defaults are sensible — you only need to override if you want to change models or paths.

| Variable             | Default                                            | Purpose                                  |
|----------------------|----------------------------------------------------|------------------------------------------|
| `OLLAMA_MODEL`       | `llama3.2:3b`                                      | LLM tag in Ollama                        |
| `OLLAMA_BASE_URL`    | `http://localhost:11434`                           | Ollama server URL                        |
| `EMBEDDING_MODEL`    | `sentence-transformers/all-MiniLM-L6-v2`           | HuggingFace embedding model              |
| `TOP_K`              | `4`                                                | Number of chunks to retrieve per query   |
| `CHUNK_SIZE`         | `1000`                                             | Characters per chunk                     |
| `CHUNK_OVERLAP`      | `200`                                              | Character overlap between chunks         |
| `PDF_DIR`            | `data/pdfs`                                        | Source PDFs                              |
| `INDEX_DIR`          | `data/faiss_index`                                 | Persisted FAISS index                    |
| `API_HOST`           | `0.0.0.0`                                          | FastAPI bind host                        |
| `API_PORT`           | `8000`                                             | FastAPI bind port                        |

---

## Troubleshooting

### "No PDFs found in data/pdfs"
You haven't run `python -m scripts.download_pdfs` yet. Either run it or drop a PDF manually into `data/pdfs/`.

### "No FAISS index found"
Run `python -m scripts.ingest` after PDFs are in place.

### "Connection refused" / Ollama errors
Ollama isn't running. Open a terminal and run `ollama serve`, or restart the Ollama desktop app.

### Model not found ("llama3.2:3b not found")
Pull it: `ollama pull llama3.2:3b`. List installed models with `ollama list`.

### `faiss-cpu` install fails
On Windows, ensure you're on Python 3.10–3.12. Python 3.13+ may not yet have pre-built faiss wheels.

### Slow first response
The embedding model (~90 MB) downloads on first run, and the LLM warms up. Second query is much faster.

### Port 8000 already in use
Set `API_PORT=8001` in `.env`, or kill the existing process.

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| **FAISS** | Free, fully local, zero infra, in-process — fast enough for small/medium corpora (< 1M vectors). No Pinecone account needed. |
| **all-MiniLM-L6-v2** | 384-dim, fast inference on CPU, strong quality-speed tradeoff for English text, completely free. Outperforms larger models at retrieval on MTEB benchmarks per parameter. |
| **chunk_size=1000 / overlap=200** | Paragraph-level units give enough context for factual compliance questions. 20% overlap prevents answer text from being split across chunk boundaries. |
| **Ollama (llama3.2:3b)** | Fully local — no API cost, no data leaves the machine (important for compliance docs). No rate limits. 3B parameter model runs comfortably on 8 GB RAM. |
| **temperature=0** | Compliance answers must be deterministic and faithful to source material. Zero temperature eliminates creative deviation. |
| **LCEL (pipe-based chain)** | Modern LangChain recommended pattern — composable, type-safe, easy to extend with rerankers or memory. |
| **Strict grounding prompt** | The prompt explicitly instructs the model to refuse if the answer isn't in context — preventing hallucination on compliance topics. |
| **Source citations returned** | Every answer ships with file + page references, so a human can verify the answer against the source document. |

---

## What This Project Demonstrates

- **End-to-end RAG pipeline** — from raw PDFs to a queryable REST API
- **Local LLM integration** — Ollama, no cloud dependency, privacy-preserving
- **Vector search** — FAISS indexing, similarity search, k-NN retrieval
- **LangChain LCEL** — modern composable chain construction
- **HuggingFace embeddings** — sentence-transformers for dense retrieval
- **FastAPI async API** — lifespan event handling, Pydantic models, CORS
- **Prompt engineering** — strict grounding, hallucination prevention, "I don't know" fallback
- **Production thinking** — chunking strategy, metadata preservation, source citation, environment config
- **Testing** — pytest suite that runs without external dependencies

---

## Scaling to 100k+ Documents

| Concern | Approach |
|---|---|
| Vector search speed | Switch FAISS flat to HNSW index; migrate to Qdrant / Weaviate for persistence |
| Embedding throughput | Batch embedding with GPU; distribute via Celery workers |
| Retrieval quality | Add cross-encoder reranking (e.g. `cross-encoder/ms-marco-MiniLM-L-6-v2`) |
| LLM quality | Upgrade to `llama3.1:70b` or cloud model behind Resilience4J circuit breaker |
| Evaluation | RAGAS metrics: faithfulness, answer relevance, context precision, context recall |
| Observability | Add OpenTelemetry tracing on retrieval + LLM spans |

---

## Integrating into AcquirerX

This service is designed to plug into the existing AcquirerX payments platform:

1. Wrap this Python service behind a thin Spring Boot proxy that calls `POST /ask` via `RestTemplate`
2. Add Resilience4J circuit breakers around the LLM call (fallback: *"Service temporarily unavailable"*)
3. Authenticate via existing JWT middleware — pass merchant/tenant context in headers
4. Queue long requests asynchronously with Kafka; expose webhook for completion
5. Add Prometheus metrics endpoint for latency, error rate, and cache hit tracking
6. Containerise with Docker and deploy to the existing Kubernetes cluster

---

## License

MIT — feel free to fork, modify, and use as a portfolio reference.

## Author

Built by **Kailash Kiradu** as a portfolio project demonstrating production-grade RAG engineering.
