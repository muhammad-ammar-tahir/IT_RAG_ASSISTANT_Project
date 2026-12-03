"""Recursive character chunking configurations and deterministic chunk IDs."""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CONFIGS: dict[str, dict[str, int]] = {
    "A": {"chunk_size": 300, "chunk_overlap": 50},
    "B": {"chunk_size": 600, "chunk_overlap": 100},
    "C": {"chunk_size": 1000, "chunk_overlap": 150},
}


def build_chunks(docs: list[Document], config_name: str) -> list[Document]:
    """Split documents into deterministic chunks for the specified configuration."""
    if config_name not in CONFIGS:
        valid = ", ".join(sorted(CONFIGS))
        raise ValueError(f"Unknown chunking config '{config_name}'. Expected one of: {valid}")

    params = CONFIGS[config_name]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=params["chunk_size"],
        chunk_overlap=params["chunk_overlap"],
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Document] = []
    doc_counters: dict[str, int] = defaultdict(int)

    for doc in docs:
        doc_id = str(doc.metadata["doc_id"])
        split_texts = splitter.split_text(doc.page_content)
        for text in split_texts:
            idx = doc_counters[doc_id]
            doc_counters[doc_id] += 1

            metadata = deepcopy(doc.metadata)
            metadata["chunk_id"] = f"{doc_id}::c{idx}"
            metadata["chunk_index"] = idx
            metadata["chunk_config"] = config_name
            chunks.append(Document(page_content=text, metadata=metadata))

    return chunks
