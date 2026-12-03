"""Build, incrementally update, and query the persistent Chroma vector index."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import AzureOpenAIEmbeddings

from src import config
from src.ingestion.chunking import build_chunks
from src.ingestion.loaders import _load_single_file, _parse_roles, clean_text

# Winning configuration from Phase 2 (01_chunking_experiment.ipynb):
# Config B (chunk_size=600, chunk_overlap=100) achieved the highest expected
# Hit@3 (~0.90) by keeping complete policy paragraphs intact without diluting
# embedding specificity.
CHOSEN_CONFIG = "B"

HASHES_FILENAME = ".file_hashes.json"


def _get_embeddings() -> AzureOpenAIEmbeddings:
    return AzureOpenAIEmbeddings(
        azure_deployment=config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
        openai_api_version=config.AZURE_OPENAI_API_VERSION,
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
    )


def _get_chroma_client() -> chromadb.PersistentClient:
    Path(config.CHROMA_DIR).mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=config.CHROMA_DIR)


def _get_vectorstore(client: chromadb.PersistentClient | None = None) -> Chroma:
    chroma_client = client or _get_chroma_client()
    return Chroma(
        client=chroma_client,
        collection_name=config.COLLECTION_NAME,
        embedding_function=_get_embeddings(),
        collection_metadata={"hnsw:space": "cosine"},
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _hashes_path() -> Path:
    return Path(config.CHROMA_DIR) / HASHES_FILENAME


def _load_hashes() -> dict[str, str]:
    path = _hashes_path()
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_hashes(hashes: dict[str, str]) -> None:
    path = _hashes_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(hashes, indent=2, sort_keys=True), encoding="utf-8")


def _serialize_metadata(meta: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """Ensure every metadata value is a Chroma-compatible primitive."""
    serialized: dict[str, str | int | float | bool] = {}
    for key, value in meta.items():
        if isinstance(value, list):
            serialized[key] = json.dumps(value)
        elif isinstance(value, (str, int, float, bool)):
            serialized[key] = value
        elif value is not None:
            serialized[key] = str(value)
    return serialized


def _load_doc_from_row(row: dict[str, str], raw_root: Path) -> list[Document]:
    doc_id = row["doc_id"].strip()
    category = row["category"].strip()
    filename = row["filename"].strip()
    file_path = raw_root / category / filename
    if not file_path.is_file():
        raise FileNotFoundError(f"Document file missing for {doc_id}: {file_path}")

    base_meta = {
        "doc_id": doc_id,
        "category": category,
        "title": row["title"].strip(),
        "filename": filename,
        "source": row["source"].strip(),
        "version": row["version"].strip(),
        "effective_date": row["effective_date"].strip(),
        "allowed_roles": _parse_roles(row["allowed_roles"]),
        "owner": row["owner"].strip(),
    }

    docs: list[Document] = []
    for part in _load_single_file(file_path):
        cleaned = clean_text(part.page_content)
        if not cleaned:
            continue
        merged = dict(base_meta)
        if "page" in part.metadata:
            merged["page"] = part.metadata["page"]
        docs.append(Document(page_content=cleaned, metadata=merged))
    return docs


def build_or_update_index(
    metadata_csv_path: str | Path | None = None,
    rebuild: bool = False,
) -> dict[str, int]:
    """Build or incrementally update the persistent Chroma index."""
    meta_path = Path(metadata_csv_path or config.METADATA_CSV_PATH).resolve()
    raw_root = meta_path.parent / "raw"

    client = _get_chroma_client()
    if rebuild:
        try:
            client.delete_collection(config.COLLECTION_NAME)
        except Exception:
            pass
        stored_hashes: dict[str, str] = {}
        print("Rebuild requested: cleared existing Chroma collection and file hashes.")
    else:
        stored_hashes = _load_hashes()

    vectorstore = _get_vectorstore(client)
    collection = client.get_or_create_collection(
        name=config.COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    with meta_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    current_rows = {row["doc_id"].strip(): row for row in rows}
    removed_doc_ids = sorted(set(stored_hashes) - set(current_rows))
    for doc_id in removed_doc_ids:
        collection.delete(where={"doc_id": doc_id})
        stored_hashes.pop(doc_id, None)
        print(f"Removed deleted document chunks: {doc_id}")

    embedded_docs = 0
    skipped_docs = 0
    upserted_chunks = 0

    for doc_id, row in current_rows.items():
        file_path = raw_root / row["category"].strip() / row["filename"].strip()
        file_hash = _sha256_file(file_path)

        if not rebuild and stored_hashes.get(doc_id) == file_hash:
            skipped_docs += 1
            continue

        # Delete prior chunks for this doc_id so edits do not leave stale chunks.
        collection.delete(where={"doc_id": doc_id})

        docs = _load_doc_from_row(row, raw_root)
        chunks = build_chunks(docs, CHOSEN_CONFIG)
        for chunk in chunks:
            chunk.metadata = _serialize_metadata(chunk.metadata)

        ids = [str(chunk.metadata["chunk_id"]) for chunk in chunks]
        if chunks:
            vectorstore.add_documents(documents=chunks, ids=ids)
            upserted_chunks += len(chunks)

        stored_hashes[doc_id] = file_hash
        embedded_docs += 1

    _save_hashes(stored_hashes)

    if embedded_docs == 0 and not removed_doc_ids:
        print(
            f"index reused: 0 documents changed, {skipped_docs} unchanged documents skipped."
        )
    else:
        print(
            f"Index sync complete (config={CHOSEN_CONFIG}): "
            f"embedded_docs={embedded_docs}, skipped_docs={skipped_docs}, "
            f"removed_docs={len(removed_doc_ids)}, upserted_chunks={upserted_chunks}."
        )

    return {
        "embedded_docs": embedded_docs,
        "skipped_docs": skipped_docs,
        "removed_docs": len(removed_doc_ids),
        "upserted_chunks": upserted_chunks,
        "total_collection_chunks": collection.count(),
    }


def similarity_search(
    query: str,
    k: int = config.DEFAULT_TOP_K,
    where_filter: dict[str, Any] | None = None,
) -> list[tuple[Document, float]]:
    """Query the persistent Chroma index without re-embedding documents."""
    print("index reused: querying persistent Chroma collection without re-embedding.")
    vectorstore = _get_vectorstore()
    return vectorstore.similarity_search_with_relevance_scores(
        query=query,
        k=k,
        filter=where_filter,
    )
