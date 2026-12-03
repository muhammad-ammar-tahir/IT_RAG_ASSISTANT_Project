"""Unified retrieval dispatcher enforcing RBAC and minimum relevance threshold."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Literal

from src import config
from src.retrieval.bm25 import bm25_search
from src.retrieval.dense import dense_search
from src.retrieval.filters import RetrievedChunk, build_where_filter
from src.retrieval.hybrid import hybrid_search

RetrievalMode = Literal["dense", "bm25", "hybrid"]


@dataclass
class RetrievalResult:
    """Structured output returned by `retrieve()`."""

    chunks: list[RetrievedChunk] = field(default_factory=list)
    method: str = "hybrid"
    latency_ms: float = 0.0
    raw_scores: list[float] = field(default_factory=list)


def _passes_threshold(chunk: RetrievedChunk, mode: str) -> bool:
    if mode == "hybrid":
        # Normalize RRF score against theoretical 2-list rank-1 maximum: 2 / (RRF_K + 1).
        max_rrf = 2.0 / (config.RRF_K + 1)
        normalized = chunk.score / max_rrf if max_rrf > 0 else 0.0
        return normalized >= config.MIN_RELEVANCE_SCORE
    return chunk.score >= config.MIN_RELEVANCE_SCORE


def retrieve(
    query: str,
    mode: str = "hybrid",
    k: int = config.DEFAULT_TOP_K,
    category: str | None = None,
    role: str = "employee",
) -> RetrievalResult:
    """Dispatch retrieval across dense, bm25, or hybrid with RBAC and threshold."""
    if mode not in {"dense", "bm25", "hybrid"}:
        raise ValueError(
            f"Unsupported retrieval mode '{mode}'. Expected 'dense', 'bm25', or 'hybrid'."
        )

    where_filter = build_where_filter(category=category, allowed_roles=[role])
    start = time.perf_counter()

    if mode == "dense":
        candidates = dense_search(query=query, k=k, where_filter=where_filter)
    elif mode == "bm25":
        candidates = bm25_search(query=query, k=k, where_filter=where_filter)
    else:
        candidates = hybrid_search(query=query, k=k, where_filter=where_filter, top_k=k)

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    raw_scores = [round(c.score, 6) for c in candidates]
    filtered = [c for c in candidates if _passes_threshold(c, mode)]

    return RetrievalResult(
        chunks=filtered,
        method=mode,
        latency_ms=latency_ms,
        raw_scores=raw_scores,
    )


__all__ = ["RetrievalMode", "RetrievalResult", "RetrievedChunk", "retrieve"]
