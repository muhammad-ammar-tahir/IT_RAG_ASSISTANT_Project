"""Hybrid retrieval combining dense and BM25 via Reciprocal Rank Fusion (RRF)."""

from __future__ import annotations

from typing import Any

from src import config
from src.retrieval.bm25 import bm25_search
from src.retrieval.dense import dense_search
from src.retrieval.filters import RetrievedChunk


def reciprocal_rank_fusion(
    dense_results: list[RetrievedChunk],
    bm25_results: list[RetrievedChunk],
    k: int = 60,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Fuse dense and BM25 ranked lists using rank-only RRF: sum 1 / (k + rank)."""
    rrf_scores: dict[str, float] = {}
    chunk_by_id: dict[str, RetrievedChunk] = {}

    for ranked_list in (dense_results, bm25_results):
        for rank, chunk in enumerate(ranked_list, start=1):
            rrf_scores[chunk.chunk_id] = rrf_scores.get(chunk.chunk_id, 0.0) + (
                1.0 / (k + rank)
            )
            if chunk.chunk_id not in chunk_by_id:
                chunk_by_id[chunk.chunk_id] = chunk

    sorted_ids = sorted(
        rrf_scores.keys(),
        key=lambda cid: rrf_scores[cid],
        reverse=True,
    )

    fused: list[RetrievedChunk] = []
    for cid in sorted_ids[:top_k]:
        base = chunk_by_id[cid]
        fused.append(
            RetrievedChunk(
                chunk_id=base.chunk_id,
                doc_id=base.doc_id,
                text=base.text,
                score=rrf_scores[cid],
                metadata=dict(base.metadata),
            )
        )
    return fused


def hybrid_search(
    query: str,
    k: int = config.DEFAULT_TOP_K,
    where_filter: dict[str, Any] | None = None,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    """Execute dense + BM25 retrieval and merge with Reciprocal Rank Fusion."""
    final_k = top_k if top_k is not None else k
    dense_hits = dense_search(query=query, k=k, where_filter=where_filter)
    bm25_hits = bm25_search(query=query, k=k, where_filter=where_filter)
    return reciprocal_rank_fusion(
        dense_results=dense_hits,
        bm25_results=bm25_hits,
        k=config.RRF_K,
        top_k=final_k,
    )
