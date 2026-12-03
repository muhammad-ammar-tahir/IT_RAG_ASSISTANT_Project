"""FastAPI backend for the Enterprise IT Helpdesk & Infrastructure RAG Assistant."""

from __future__ import annotations

import csv
import json
import logging
import time
from pathlib import Path
from typing import Any, Literal

import chromadb
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from src import config
from src.generation.pipeline import answer_question
from src.ingestion.build_index import CHOSEN_CONFIG, build_or_update_index
from src.retrieval.filters import user_can_access
from src.security.rbac import VALID_ROLES, enforce_role, get_user_role
from src.security.validators import MAX_QUESTION_LENGTH

logger = logging.getLogger("it_rag_api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

ALLOWED_CATEGORIES: frozenset[str] = frozenset(
    {"network", "security", "hardware", "software", "cloud_devops"}
)
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".md", ".txt", ".csv", ".pdf", ".docx"})


class AskRequest(BaseModel):
    question: str = Field(..., description="Natural-language IT helpdesk question.")
    role: Literal["employee", "it_support", "admin"] = "employee"
    mode: Literal["dense", "bm25", "hybrid"] = "hybrid"
    top_k: int = Field(default=config.DEFAULT_TOP_K, ge=1, le=20)
    category: str | None = None

    @field_validator("question")
    @classmethod
    def check_question(cls, value: str) -> str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("Question must be valid UTF-8.") from exc
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be empty.")
        if len(cleaned) > MAX_QUESTION_LENGTH:
            raise ValueError(f"Question exceeds maximum length of {MAX_QUESTION_LENGTH} characters.")
        if not any(ch.isalnum() for ch in cleaned):
            raise ValueError("Question must contain alphanumeric characters, not only punctuation.")
        return cleaned

    @field_validator("category")
    @classmethod
    def check_category(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if cleaned not in ALLOWED_CATEGORIES:
            raise ValueError(f"Unknown category '{cleaned}'.")
        return cleaned


class AskResponse(BaseModel):
    answer: str
    citations: list[dict[str, Any]]
    latency_ms: float
    abstained: bool
    method: str
    reason: str = "ok"


class HealthResponse(BaseModel):
    status: str
    collection_name: str
    indexed_chunks: int
    chunk_config: str


class SourcesResponse(BaseModel):
    role: str
    count: int
    sources: list[dict[str, Any]]


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    category: str
    chunks_indexed: int
    total_collection_chunks: int


class MetricsResponse(BaseModel):
    available: bool
    metrics: dict[str, Any]
    source_file: str


app = FastAPI(
    title="Harborline IT RAG Assistant API",
    version="1.0.0",
    description="Enterprise IT Helpdesk & Infrastructure Knowledge Assistant",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next: Any) -> Any:
    start = time.perf_counter()
    response = await call_next(request)
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    logger.info(
        "method=%s path=%s status=%s latency_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        latency_ms,
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    messages = [err.get("msg", "Invalid input") for err in exc.errors()]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "; ".join(messages),
            "errors": exc.errors(),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Internal server error: {type(exc).__name__}"},
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    indexed_chunks = 0
    try:
        client = chromadb.PersistentClient(path=config.CHROMA_DIR)
        collection = client.get_or_create_collection(name=config.COLLECTION_NAME)
        indexed_chunks = collection.count()
    except Exception:
        indexed_chunks = 0

    return HealthResponse(
        status="ok",
        collection_name=config.COLLECTION_NAME,
        indexed_chunks=indexed_chunks,
        chunk_config=CHOSEN_CONFIG,
    )


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, raw_request: Request) -> AskResponse:
    header_role = raw_request.headers.get("X-User-Role")
    effective_role = header_role.strip().lower() if header_role else request.role
    if effective_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Unknown role '{effective_role}'.",
        )

    result = answer_question(
        question=request.question,
        role=effective_role,
        mode=request.mode,
        k=request.top_k,
        category=request.category,
    )
    return AskResponse(
        answer=result.answer,
        citations=result.citations,
        latency_ms=result.latency_ms,
        abstained=result.abstained,
        method=request.mode,
        reason=result.reason,
    )


@app.get("/sources", response_model=SourcesResponse)
def sources(role: str = Depends(get_user_role)) -> SourcesResponse:
    meta_path = Path(config.METADATA_CSV_PATH)
    if not meta_path.is_file():
        return SourcesResponse(role=role, count=0, sources=[])

    authorized: list[dict[str, Any]] = []
    with meta_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if user_can_access(role, row["allowed_roles"]):
                authorized.append(
                    {
                        "doc_id": row["doc_id"].strip(),
                        "category": row["category"].strip(),
                        "title": row["title"].strip(),
                        "filename": row["filename"].strip(),
                        "version": row["version"].strip(),
                        "effective_date": row["effective_date"].strip(),
                        "allowed_roles": row["allowed_roles"].strip(),
                        "owner": row["owner"].strip(),
                    }
                )
    return SourcesResponse(role=role, count=len(authorized), sources=authorized)


@app.post("/upload", response_model=UploadResponse)
async def upload(
    file: UploadFile = File(...),
    category: str = Form(...),
    title: str = Form(...),
    allowed_roles: str = Form("employee|it_support|admin"),
    version: str = Form("1.0"),
    effective_date: str = Form("2026-12-03"),
    owner: str = Form("IT Operations"),
    role: str = Depends(enforce_role(["admin"])),
) -> UploadResponse:
    cat = category.strip()
    if cat not in ALLOWED_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid category '{cat}'. Expected one of: {sorted(ALLOWED_CATEGORIES)}.",
        )

    filename = Path(file.filename or "").name
    ext = Path(filename).suffix.lower()
    if not filename or ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}.",
        )

    roles_list = [r.strip() for r in allowed_roles.split("|") if r.strip()]
    if not roles_list or any(r not in VALID_ROLES for r in roles_list):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="allowed_roles must be pipe-separated values from {employee, it_support, admin}.",
        )

    dest = config.RAW_DATA_DIR / cat / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    dest.write_bytes(content)

    meta_path = Path(config.METADATA_CSV_PATH)
    with meta_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    existing = next(
        (r for r in rows if r["category"].strip() == cat and r["filename"].strip() == filename),
        None,
    )
    if existing:
        doc_id = existing["doc_id"].strip()
        existing["title"] = title.strip()
        existing["version"] = version.strip()
        existing["effective_date"] = effective_date.strip()
        existing["allowed_roles"] = "|".join(roles_list)
        existing["owner"] = owner.strip()
    else:
        prefix = {
            "network": "NET",
            "security": "SEC",
            "hardware": "HW",
            "software": "SW",
            "cloud_devops": "CLD",
        }[cat]
        doc_id = f"{prefix}-{len(rows) + 1:03d}"
        rows.append(
            {
                "doc_id": doc_id,
                "category": cat,
                "title": title.strip(),
                "filename": filename,
                "source": f"synthetic://harborline-itkb/{cat}/{doc_id}",
                "version": version.strip(),
                "effective_date": effective_date.strip(),
                "allowed_roles": "|".join(roles_list),
                "owner": owner.strip(),
            }
        )

    with meta_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    stats = build_or_update_index(rebuild=False)
    return UploadResponse(
        doc_id=doc_id,
        filename=filename,
        category=cat,
        chunks_indexed=stats["upserted_chunks"],
        total_collection_chunks=stats["total_collection_chunks"],
    )


@app.get("/metrics", response_model=MetricsResponse)
def metrics(role: str = Depends(enforce_role(["admin"]))) -> MetricsResponse:
    metrics_path = config.PROJECT_ROOT / "eval" / "results" / "metrics.json"
    if not metrics_path.is_file():
        return MetricsResponse(
            available=False,
            metrics={},
            source_file=str(metrics_path),
        )
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    return MetricsResponse(
        available=True,
        metrics=data,
        source_file=str(metrics_path),
    )
