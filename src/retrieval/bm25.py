"""Pure keyword BM25Okapi retrieval with index-hash caching."""

from __future__ import annotations

import hashlib
import re
from typing import Any

import chromadb
from rank_bm25 import BM25Okapi

from src import config
from src.retrieval.filters import (
    RetrievedChunk,
    matches_where_filter,
    parse_allowed_roles,
)

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
        "has", "have", "he", "in", "is", "it", "its", "of", "on", "or", "that",
        "the", "to", "was", "were", "will", "with", "this", "these", "those",
        "what", "which", "who", "whom", "when", "where", "why", "how", "can",
        "could", "should", "would", "do", "does", "did", "not", "no", "yes",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_BM25_CACHE: dict[str, Any] = {
    "index_hash": None,
    "bm25": None,
    "records": [],
}


def tokenize(text: str) -> list[str]:
    """Lowercase, strip punctuation, and drop English stopwords."""
    tokens = _TOKEN_RE.findall(text.lower())
    return [tok for tok in tokens if tok not in _STOPWORDS]


def _compute_corpus_hash(ids: list[str], docs: list[str]) -> str:
    digest = hashlib.sha256()
    for chunk_id, text in sorted(zip(ids, docs)):
        digest.update(f"{chunk_id}:{len(text)}\n".encode("utf-8"))
    return digest.hexdigest()


def _get_bm25_index() -> tuple[BM25Okapi, list[dict[str, Any]]]:
    client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    collection = client.get_or_create_collection(name=config.COLLECTION_NAME)
    payload = collection.get(include=["documents", "metadatas"])

    ids: list[str] = payload.get("ids") or []
    docs: list[str] = payload.get("documents") or []
    metas: list[dict[str, Any]] = payload.get("metadatas") or []

    corpus_hash = _compute_corpus_hash(ids, docs)
    if _BM25_CACHE["index_hash"] == corpus_hash and _BM25_CACHE["bm25"] is not None:
        return _BM25_CACHE["bm25"], _BM25_CACHE["records"]

    records: list[dict[str, Any]] = []
    tokenized_corpus: list[list[str]] = []
    for chunk_id, text, meta in zip(ids, docs, metas):
        meta_copy = dict(meta or {})
        tokenized_corpus.append(tokenize(text))
        records.append(
            {
                "chunk_id": str(meta_copy.get("chunk_id", chunk_id)),
                "doc_id": str(meta_copy.get("doc_id", "")),
                "text": text,
                "metadata": meta_copy,
            }
        )

    bm25 = BM25Okapi(tokenized_corpus) if tokenized_corpus else BM25Okapi([[""]])
    _BM25_CACHE["index_hash"] = corpus_hash
    _BM25_CACHE["bm25"] = bm25
    _BM25_CACHE["records"] = records
    return bm25, records


def bm25_search(
    query: str,
    k: int = config.DEFAULT_TOP_K,
    where_filter: dict[str, Any] | None = None,
) -> list[RetrievedChunk]:
    """Run BM25 keyword search and apply metadata/RBAC where_filter after scoring."""
    bm25, records = _get_bm25_index()
    if not records:
        return []

    query_tokens = tokenize(query)
    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)
    scored_candidates: list[tuple[float, dict[str, Any]]] = []
    for score, record in zip(scores, records):
        if score <= 0.0:
            continue
        if not matches_where_filter(record["metadata"], where_filter):
            continue
        scored_candidates.append((float(score), record))

    scored_candidates.sort(key=lambda item: item[0], reverse=True)

    results: list[RetrievedChunk] = []
    for score, record in scored_candidates[:k]:
        meta = dict(record["metadata"])
        meta["allowed_roles"] = parse_allowed_roles(meta.get("allowed_roles", []))
        results.append(
            RetrievedChunk(
                chunk_id=record["chunk_id"],
                doc_id=record["doc_id"],
                text=record["text"],
                score=score,
                metadata=meta,
            )
        )
    return results
