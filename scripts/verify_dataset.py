"""Validate the synthetic Enterprise IT knowledge-base dataset.

Checks required by Phase 1:
- at least 25 documents
- at least 5 categories
- at least 3 file formats
- every metadata path exists on disk
- every role is one of employee, it_support, admin

Also checks that each file contains the version header and that the header
matches version and effective_date in data/metadata.csv.
"""

from __future__ import annotations

import csv
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
META_PATH = ROOT / "data" / "metadata.csv"
RAW_ROOT = ROOT / "data" / "raw"

REQUIRED_COLUMNS = [
    "doc_id",
    "category",
    "title",
    "filename",
    "source",
    "version",
    "effective_date",
    "allowed_roles",
    "owner",
]
VALID_ROLES = {"employee", "it_support", "admin"}
HEADER_RE = re.compile(r"Version: \d+\.\d+ \| Effective: \d{4}-\d{2}-\d{2}")
HEADER_RE_BYTES = re.compile(br"Version: \d+\.\d+ \| Effective: \d{4}-\d{2}-\d{2}")
WORD_TEXT = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"


def header_from_text(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines[0].strip() if lines else ""


def header_from_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml_bytes = archive.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    blob = "".join(node.text or "" for node in root.iter(WORD_TEXT))
    match = HEADER_RE.search(blob)
    return match.group(0) if match else ""


def header_from_pdf(path: Path) -> str:
    match = HEADER_RE_BYTES.search(path.read_bytes())
    return match.group(0).decode("ascii") if match else ""


def main() -> int:
    errors: list[str] = []
    if not META_PATH.is_file():
        print("Dataset verification: FAIL")
        print(f"  - missing metadata file: {META_PATH}")
        return 1

    with META_PATH.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        missing = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
        if missing:
            print("Dataset verification: FAIL")
            print(f"  - metadata.csv missing columns: {', '.join(missing)}")
            return 1
        rows = list(reader)

    print("Dataset verification")
    print(f"Metadata rows: {len(rows)}")
    if len(rows) < 25:
        errors.append(f"expected at least 25 documents, found {len(rows)}")

    doc_ids = [row["doc_id"].strip() for row in rows]
    if len(doc_ids) != len(set(doc_ids)):
        errors.append("duplicate doc_id values in metadata.csv")

    categories = sorted({row["category"].strip() for row in rows})
    print(f"Categories ({len(categories)}): {', '.join(categories)}")
    if len(categories) < 5:
        errors.append(f"expected at least 5 categories, found {len(categories)}")

    counts: dict[str, int] = {}
    extensions: dict[str, int] = {}
    for row in rows:
        doc_id = row["doc_id"].strip()
        category = row["category"].strip()
        filename = row["filename"].strip()
        counts[category] = counts.get(category, 0) + 1
        extension = Path(filename).suffix.lower()
        extensions[extension] = extensions.get(extension, 0) + 1

        path = RAW_ROOT / category / filename
        if not path.is_file():
            errors.append(f"{doc_id}: missing file {path}")
            continue

        roles = [part.strip() for part in row["allowed_roles"].split("|") if part.strip()]
        if not roles:
            errors.append(f"{doc_id}: allowed_roles is empty")
        for role in roles:
            if role not in VALID_ROLES:
                errors.append(f"{doc_id}: invalid role '{role}'")

        if extension in {".md", ".txt", ".csv"}:
            found = header_from_text(path)
        elif extension == ".docx":
            found = header_from_docx(path)
        elif extension == ".pdf":
            found = header_from_pdf(path)
        else:
            errors.append(f"{doc_id}: unsupported extension {extension}")
            continue

        expected = (
            f"Version: {row['version'].strip()} | Effective: {row['effective_date'].strip()}"
        )
        if found != expected:
            errors.append(f"{doc_id}: header {found!r} does not match metadata {expected!r}")

    print("Files per category:")
    for category in sorted(counts):
        print(f"  {category}: {counts[category]}")

    format_summary = ", ".join(
        f"{extension}={count}" for extension, count in sorted(extensions.items())
    )
    print(f"Formats ({len(extensions)}): {format_summary}")
    if len(extensions) < 3:
        errors.append(f"expected at least 3 formats, found {len(extensions)}")

    if errors:
        print("Dataset verification: FAIL")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("Role check: all roles in {employee, it_support, admin}")
    print("File check: all metadata paths exist")
    print("Header check: version line matches metadata")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
