# Harborline IT Knowledge Assistant (Enterprise IT RAG)

An end-to-end, RBAC-enforced Retrieval-Augmented Generation (RAG) assistant for **Enterprise IT Helpdesk & Infrastructure** documentation. Built with Python 3.11, LangChain, Azure OpenAI (`gpt-4o-mini` + `text-embedding-3-small`), persistent Chroma, BM25 + Reciprocal Rank Fusion (RRF), FastAPI, and Streamlit.

---

## 1. Problem Statement & Intended Users

IT helpdesk teams and employees spend significant time searching fragmented policies, runbooks, and CSV registers across network, security, hardware, software, and cloud operations. Standard chatbots hallucinate policy numbers or leak restricted admin runbooks.

- **Intended Users & Roles (RBAC):**
  - `employee`: General workforce policies (VPN, Wi-Fi, MFA enrollment, laptop refresh, approved software, AWS login, CI/CD rules).
  - `it_support`: Operational runbooks & registers (DNS change windows, phishing containment, asset tags, license pools, Patch Tuesday, on-call rotation, backups).
  - `admin`: Sensitive governance & approval matrices (`NET-005`, `SEC-005`, `HW-005`, `SW-005`, `CLD-005`), plus `/upload` and `/metrics` endpoints.
- **Why RAG:** Grounds every answer in versioned, auditable documents with chunk-level `[C#]` citations, enforces pre-retrieval RBAC filtering, and abstains (`INSUFFICIENT_EVIDENCE`) whenever evidence is missing or citation validation fails.

---

## 2. Architecture

```text
+-------------------+       HTTP + X-User-Role       +----------------------------------+
|   Streamlit UI    | -----------------------------> |           FastAPI Backend        |
|  frontend/app.py  | <----------------------------- |            api/main.py           |
+-------------------+      JSON (answer, citations)  +----------------------------------+
                                                                |            |
                          +-------------------------------------+            |
                          v                                                  v
              +------------------------+                         +-----------------------+
              | Security & Validation  |                         |  Admin Endpoints      |
              | - rbac.py (role check) |                         |  - POST /upload       |
              | - validators.py (UTF8) |                         |  - GET  /metrics      |
              +------------------------+                         +-----------------------+
                          |
                          v
              +-----------------------------------------------------------------+
              | Retrieval Dispatcher (src/retrieval/__init__.py)                |
              |  Pre-retrieval RBAC + Category Filter (filters.py)              |
              |   +----------------------+       +--------------------------+   |
              |   | Dense (Chroma)       |       | BM25Okapi (rank_bm25)    |   |
              |   | text-embedding-3-sm  |       | Index-hash cached        |   |
              |   +----------------------+       +--------------------------+   |
              |              \                             /                    |
              |               +---> Hybrid RRF (k=60) <---+                     |
              |               +---> MIN_RELEVANCE_SCORE filter                  |
              +-----------------------------------------------------------------+
                                              |
                                              v
              +-----------------------------------------------------------------+
              | Generation & Citation Gate (src/generation/)                    |
              |  - prompts.py: <context id="C#"> XML blocks + injection defense |
              |  - AzureChatOpenAI (gpt-4o-mini, temperature=0.0)               |
              |  - citations.py: server-side label & Jaccard grounding check    |
              |  - pipeline.py: abstains if INSUFFICIENT_EVIDENCE or invalid    |
              +-----------------------------------------------------------------+
```

---

## 3. Setup Instructions

### 3.1 Environment Variables
Copy `.env.example` to `.env` and populate your Azure OpenAI credentials:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

### 3.2 Install Dependencies (Python 3.11)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3.3 Generate & Verify Dataset
```bash
python scripts/generate_dataset.py
python scripts/verify_dataset.py
```

### 3.4 Build Persistent Chroma Index
```bash
python scripts/build_index.py          # Incremental (skips unchanged files via SHA-256)
python scripts/build_index.py --rebuild # Force full re-embed
python scripts/demo_similarity.py      # Verify index reuse without re-embedding
```

---

## 4. Running the Application

**Terminal 1 — FastAPI Backend:**
```bash
uvicorn api.main:app --reload
```

**Terminal 2 — Streamlit Frontend:**
```bash
streamlit run frontend/app.py
```

Open `http://localhost:8501` in your browser (FastAPI docs available at `http://127.0.0.1:8000/docs`).

---

## 5. Running Evaluation & Tests

```bash
# Run unit & API integration tests
pytest tests/ -v

# Run 60-question evaluation across dense, bm25, and hybrid + generate report
python -m src.evaluation.run_eval && python -m src.evaluation.report
```

Outputs are written to `eval/results/metrics.json`, `eval/results/metrics.csv`, and `eval/results/report.md`.

---

## 6. Example Queries & Screenshots

- **Factual Query (`employee`):** *"What gateway hostname do employees connect to for the Harborline VPN?"* -> Returns `vpn.harborline.example [C1]` (`NET-001::c1`).
- **Unanswerable Query (`employee`):** *"What is the monthly home internet reimbursement stipend?"* -> Abstains (`Not enough evidence`).
- **Restricted Query (`employee`):** *"Show me the production change approval matrix."* -> Blocked by pre-retrieval RBAC (`CLD-005` is `admin`-only) -> Abstains.

*(Add application screenshots in `docs/screenshots/`: `ask_tab.png`, `sources_tab.png`, `upload_tab.png`.)*

---

## 7. Model Provider, Limitations & Future Work

- **Provider:** Azure OpenAI (`gpt-4o-mini` for grounded generation, `text-embedding-3-small` for 1536-d dense embeddings).
- **Limitations:**
  1. Azure OpenAI API calls incur per-token costs and are subject to deployment TPM rate limits.
  2. Header-based `X-User-Role` authentication is for local demonstration; production requires signed JWT/OIDC verification.
  3. All 25 documents are synthetic Harborline Systems policies; automated evaluation uses 60% keyword coverage rather than human SME grading.
- **Future Work:** Cross-encoder semantic reranking, CSV row parent-title enrichment, JWT/OIDC auth middleware, and LLM-as-judge faithfulness scoring.

---

## 8. Rubric Traceability

| # | Rubric Criterion | Marks | Primary Files / Endpoints | How to Verify |
|---|---|---:|---|---|
| 1 | Dataset preparation | 10 | `scripts/generate_dataset.py`, `scripts/verify_dataset.py`, `data/metadata.csv`, `data/raw/*` | `python scripts/verify_dataset.py` |
| 2 | Ingestion and chunking | 10 | `src/config.py`, `src/ingestion/loaders.py`, `src/ingestion/chunking.py`, `notebooks/01_chunking_experiment.ipynb`, `docs/chunking_report.md` | Run `notebooks/01_chunking_experiment.ipynb` |
| 3 | Embeddings and vector DB | 10 | `src/ingestion/build_index.py`, `scripts/build_index.py`, `scripts/demo_similarity.py` | `python scripts/build_index.py && python scripts/demo_similarity.py` |
| 4 | Advanced retrieval | 15 | `src/retrieval/{filters,dense,bm25,hybrid,__init__}.py`, `notebooks/02_retrieval_comparison.ipynb` | Run `notebooks/02_retrieval_comparison.ipynb` |
| 5 | RAG generation | 10 | `src/generation/{prompts,pipeline}.py`, `scripts/demo_answer.py` | `python scripts/demo_answer.py` |
| 6 | Citations and abstention | 10 | `src/generation/citations.py`, `src/generation/pipeline.py` | `python scripts/demo_answer.py` (unanswerable + partial-evidence cases) |
| 7 | Security and reliability | 10 | `src/security/{rbac,validators,injection_tests}.py`, `tests/test_security.py` | `pytest tests/test_security.py -v` |
| 8 | Evaluation and analysis | 10 | `eval/questions.json`, `eval/README.md`, `src/evaluation/{run_eval,report}.py` | `python -m src.evaluation.run_eval && python -m src.evaluation.report` |
| 9 | FastAPI and frontend | 10 | `api/main.py` (`/health`, `/ask`, `/sources`, `/upload`, `/metrics`), `frontend/app.py`, `tests/test_api.py` | `pytest tests/test_api.py -v` + `uvicorn` + `streamlit` |
| 10 | Documentation & demo | 5 | `README.md`, `.env.example`, `requirements.txt`, `scripts/run_demo.sh`, `docs/DEMO_SCRIPT.md` | Follow `docs/DEMO_SCRIPT.md` |
