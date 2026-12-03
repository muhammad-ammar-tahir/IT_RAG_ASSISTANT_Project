"""Document loaders and text normalization for the IT knowledge base."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from langchain_community.document_loaders import (
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)
from langchain_core.documents import Document

_BOILERPLATE_PATTERNS = (
    re.compile(r"^\s*Page\s+\d+(?:\s+of\s+\d+)?\s*$", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*Harborline Systems IT Knowledge Base \(synthetic\)\.\s*$", re.MULTILINE),
    re.compile(
        r"^\s*Publisher:\s*Harborline Systems IT Knowledge Base \(synthetic\)\.\s*$",
        re.MULTILINE,
    ),
    re.compile(
        r"^\s*This document is invented for a university assignment\."
        r"\s*It is not an operational policy of any real company\.\s*$",
        re.MULTILINE,
    ),
    re.compile(r"^\s*-\s*\d+\s*-\s*$", re.MULTILINE),
)


def clean_text(text: str) -> str:
    """Strip headers/footers/page numbers and collapse excessive whitespace."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    for pattern in _BOILERPLATE_PATTERNS:
        normalized = pattern.sub("", normalized)

    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
    collapsed = "\n".join(lines)
    collapsed = re.sub(r"\n{3,}", "\n\n", collapsed)
    return collapsed.strip()


def _parse_roles(raw_roles: str) -> list[str]:
    return [role.strip() for role in raw_roles.split("|") if role.strip()]


def _load_single_file(file_path: Path) -> list[Document]:
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return PyPDFLoader(str(file_path)).load()
    if suffix == ".docx":
        return Docx2txtLoader(str(file_path)).load()
    if suffix == ".txt":
        return TextLoader(str(file_path), encoding="utf-8").load()
    if suffix == ".md":
        return UnstructuredMarkdownLoader(str(file_path)).load()
    if suffix == ".csv":
        return CSVLoader(file_path=str(file_path), encoding="utf-8").load()
    raise ValueError(f"Unsupported file format '{suffix}' for {file_path}")


def load_all_docs(metadata_csv_path: str | Path) -> list[Document]:
    """Load all documents listed in metadata.csv with normalized text and metadata."""
    meta_path = Path(metadata_csv_path).resolve()
    if not meta_path.is_file():
        raise FileNotFoundError(f"Metadata file not found: {meta_path}")

    raw_root = meta_path.parent / "raw"
    documents: list[Document] = []

    with meta_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            doc_id = row["doc_id"].strip()
            category = row["category"].strip()
            filename = row["filename"].strip()
            file_path = raw_root / category / filename
            if not file_path.is_file():
                raise FileNotFoundError(f"Document file missing for {doc_id}: {file_path}")

            allowed_roles = _parse_roles(row["allowed_roles"])
            base_metadata = {
                "doc_id": doc_id,
                "category": category,
                "title": row["title"].strip(),
                "filename": filename,
                "source": row["source"].strip(),
                "version": row["version"].strip(),
                "effective_date": row["effective_date"].strip(),
                "allowed_roles": allowed_roles,
                "owner": row["owner"].strip(),
            }

            loaded_parts = _load_single_file(file_path)
            for part in loaded_parts:
                cleaned = clean_text(part.page_content)
                if not cleaned:
                    continue
                merged_meta = dict(base_metadata)
                if "page" in part.metadata:
                    merged_meta["page"] = part.metadata["page"]
                documents.append(Document(page_content=cleaned, metadata=merged_meta))

    return documents
