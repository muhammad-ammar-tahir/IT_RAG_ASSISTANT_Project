"""Dense vector retrieval backed by persistent Chroma and Azure embeddings."""

from __future__ import annotations

from typing import Any

import chromadb
from langchain_chroma import Chroma
from langchain_openai import AzureOpenAIEmbeddings

from src import config
from src.retrieval.filters import RetrievedChunk, parse_allowed_roles


def _get_vectorstore() -> Chroma:
    embeddings = AzureOpenAIEmbeddings(
        azure_deployment=config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
        openai_api_version=config.AZURE_OPENAI_API_VERSION,
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
    )
    client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    return Chroma(
        client=client,
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        collection_metadata={"hnsw:space": "cosine"},
    )


def _distance_to_similarity(distance: float) -> float:
    """Convert Chroma cosine distance into a bounded [0.0, 1.0] similarity score."""
    return max(0.0, min(1.0, 1.0 - float(distance)))


def dense_search(
    query: str,
    k: int = config.DEFAULT_TOP_K,
    where_filter: dict[str, Any] | None = None,
) -> list[RetrievedChunk]:
    """Run dense similarity search with pre-scoring Chroma metadata/RBAC filters."""
    vectorstore = _get_vectorstore()
    raw_results = vectorstore.similarity_search_with_score(
        query=query,
        k=k,
        filter=where_filter,
    )

    chunks: list[RetrievedChunk] = []
    for doc, distance in raw_results:
        meta = dict(doc.metadata)
        meta["allowed_roles"] = parse_allowed_roles(meta.get("allowed_roles", []))
        chunks.append(
            RetrievedChunk(
                chunk_id=str(meta.get("chunk_id", "")),
                doc_id=str(meta.get("doc_id", "")),
                text=doc.page_content,
                score=_distance_to_similarity(distance),
                metadata=meta,
            )
        )
    return chunks
