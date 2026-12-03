"""Demonstrate similarity search reusing the persistent Chroma index."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.build_index import similarity_search


def main() -> int:
    query = "What is the absolute session lifetime and idle timeout for Cisco Secure Client VPN?"
    print(f"Query: {query}")
    results = similarity_search(query=query, k=3)
    for rank, (doc, score) in enumerate(results, start=1):
        chunk_id = doc.metadata.get("chunk_id", "unknown")
        filename = doc.metadata.get("filename", "unknown")
        snippet = doc.page_content[:140].replace("\n", " ")
        print(f"{rank}. [{chunk_id}] ({filename}) score={score:.4f} | {snippet}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
