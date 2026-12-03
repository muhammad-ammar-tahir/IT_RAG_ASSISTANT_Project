"""CLI wrapper to build or incrementally update the persistent Chroma index."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.build_index import build_or_update_index


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build or incrementally update the persistent Chroma index."
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Force a full rebuild and re-embed all documents.",
    )
    args = parser.parse_args()

    stats = build_or_update_index(rebuild=args.rebuild)
    print(f"Collection chunk count: {stats['total_collection_chunks']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
