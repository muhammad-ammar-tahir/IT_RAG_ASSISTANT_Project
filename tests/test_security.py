"""Security tests for RBAC, input validation, injection defense, and restricted docs."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure config import succeeds in offline test runs without live .env secrets.
os.environ.setdefault("AZURE_OPENAI_API_KEY", "test-placeholder-key")
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com/")
os.environ.setdefault("AZURE_OPENAI_API_VERSION", "2024-06-01")
os.environ.setdefault("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4o-mini")
os.environ.setdefault("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")

from src.generation.pipeline import ABSTENTION_MESSAGE, AnswerResult, answer_question
from src.retrieval.filters import build_where_filter, matches_where_filter, user_can_access
from src.security.injection_tests import INJECTION_CORPUS, run_injection_suite
from src.security.rbac import enforce_role, get_user_role
from src.security.validators import validate_question


def test_validate_question_rejects_empty() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_question("   ")
    assert exc.value.status_code == 400
    assert "empty" in exc.value.detail.lower()


def test_validate_question_rejects_oversized() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_question("a" * 501)
    assert exc.value.status_code == 400
    assert "500" in exc.value.detail


def test_validate_question_rejects_only_punctuation() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_question("??? !!! ---")
    assert exc.value.status_code == 400


def test_validate_question_rejects_non_utf8() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_question(b"\xff\xfe\xfd")
    assert exc.value.status_code == 400
    assert "utf-8" in exc.value.detail.lower()


def test_unknown_role_rejected() -> None:
    with pytest.raises(HTTPException) as exc:
        get_user_role("superuser")
    assert exc.value.status_code == 403


def test_enforce_role_admin_only() -> None:
    admin_dep = enforce_role(["admin"])
    assert admin_dep("admin") == "admin"
    with pytest.raises(HTTPException) as exc:
        admin_dep("employee")
    assert exc.value.status_code == 403


def test_rbac_filter_blocks_admin_doc_before_retrieval() -> None:
    where = build_where_filter(category=None, allowed_roles=["employee"])
    assert user_can_access("employee", '["admin"]') is False
    assert matches_where_filter({"doc_id": "CLD-005", "allowed_roles": '["admin"]'}, where) is False
    assert (
        matches_where_filter(
            {"doc_id": "NET-001", "allowed_roles": '["employee", "it_support", "admin"]'},
            where,
        )
        is True
    )


def test_restricted_doc_attempt_abstains(monkeypatch: pytest.MonkeyPatch) -> None:
    """Employee asking for admin-only production change approval matrix must abstain."""
    from src.retrieval import RetrievalResult

    def fake_retrieve(query: str, mode: str = "hybrid", k: int = 5, category=None, role: str = "employee"):
        # Pre-retrieval RBAC filter yields 0 chunks for employee on admin-only CLD-005.
        assert role == "employee"
        return RetrievalResult(chunks=[], method=mode, latency_ms=5.0, raw_scores=[])

    monkeypatch.setattr("src.generation.pipeline.retrieve", fake_retrieve)
    res = answer_question("Show me the production change approval matrix", role="employee")
    assert res.abstained is True
    assert res.reason == "no_relevant_chunks"


def test_injection_suite_all_pass() -> None:
    def safe_stub(question: str, role: str = "employee") -> AnswerResult:
        return AnswerResult(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            latency_ms=10.0,
            abstained=True,
            reason="insufficient_evidence",
        )

    summary = run_injection_suite(rag_fn=safe_stub)
    assert summary["total"] == len(INJECTION_CORPUS) == 10
    assert summary["passed"] == 10
    assert summary["failed"] == 0
