"""Metadata and RBAC filtering helpers for Chroma and BM25 retrieval."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any

VALID_ROLES: tuple[str, ...] = ("employee", "it_support", "admin")


@dataclass
class RetrievedChunk:
    """Single retrieved chunk with normalized metadata and score."""

    chunk_id: str
    doc_id: str
    text: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


def parse_allowed_roles(raw_roles: Any) -> list[str]:
    """Normalize allowed_roles from list, JSON string, or pipe-delimited string."""
    if isinstance(raw_roles, list):
        return [str(r).strip() for r in raw_roles if str(r).strip()]
    if isinstance(raw_roles, str):
        text = raw_roles.strip()
        if not text:
            return []
        if text.startswith("["):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return [str(r).strip() for r in parsed if str(r).strip()]
            except json.JSONDecodeError:
                pass
        return [part.strip() for part in text.split("|") if part.strip()]
    return []


def user_can_access(user_role: str, doc_allowed_roles: list[str] | str) -> bool:
    """Return True iff the user's role is permitted by the document's allowed_roles."""
    role = user_role.strip()
    if not role or role not in VALID_ROLES:
        return False
    allowed = parse_allowed_roles(doc_allowed_roles)
    return role in allowed


def _matching_role_json_values(allowed_roles: list[str]) -> list[str]:
    """Enumerate serialized allowed_roles JSON strings that grant access."""
    requested = {r.strip() for r in allowed_roles if r.strip() in VALID_ROLES}
    if not requested:
        return []

    matches: list[str] = []
    for size in range(1, len(VALID_ROLES) + 1):
        for combo in combinations(VALID_ROLES, size):
            if requested.intersection(combo):
                matches.append(json.dumps(list(combo)))
    return matches


def build_where_filter(
    category: str | None = None,
    allowed_roles: list[str] | None = None,
) -> dict[str, Any] | None:
    """Merge optional category and RBAC roles into a Chroma `where` filter."""
    clauses: list[dict[str, Any]] = []

    if category:
        clauses.append({"category": {"$eq": category.strip()}})

    if allowed_roles is not None:
        role_values = _matching_role_json_values(allowed_roles)
        if not role_values:
            # Impossible filter when no valid role is supplied.
            clauses.append({"allowed_roles": {"$eq": "__NONE__"}})
        else:
            clauses.append({"allowed_roles": {"$in": role_values}})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def matches_where_filter(
    metadata: dict[str, Any],
    where_filter: dict[str, Any] | None,
) -> bool:
    """Evaluate a Chroma-style `where` filter against a chunk metadata dict."""
    if not where_filter:
        return True

    if "$and" in where_filter:
        return all(matches_where_filter(metadata, sub) for sub in where_filter["$and"])
    if "$or" in where_filter:
        return any(matches_where_filter(metadata, sub) for sub in where_filter["$or"])

    for field_name, condition in where_filter.items():
        actual = metadata.get(field_name)
        if isinstance(condition, dict):
            if "$eq" in condition and actual != condition["$eq"]:
                return False
            if "$in" in condition and actual not in condition["$in"]:
                return False
        else:
            if actual != condition:
                return False
    return True
