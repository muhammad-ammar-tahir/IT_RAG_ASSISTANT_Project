"""End-to-end LangChain RAG generation pipeline with abstention enforcement."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from src import config
from src.generation.citations import validate_citations
from src.generation.prompts import SYSTEM_PROMPT, USER_TEMPLATE, format_context_blocks
from src.retrieval import retrieve
from src.retrieval.filters import RetrievedChunk

ABSTENTION_MESSAGE = (
    "I cannot answer this question based on the authorized documents available to your role."
)


@dataclass
class AnswerResult:
    """Structured RAG response returned by `answer_question()`."""

    answer: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    latency_ms: float = 0.0
    abstained: bool = False
    reason: str = "ok"


def _get_llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_deployment=config.AZURE_OPENAI_CHAT_DEPLOYMENT,
        openai_api_version=config.AZURE_OPENAI_API_VERSION,
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
        temperature=0.0,
    )


def _build_citation_payload(
    valid_labels: list[str],
    chunks: list[RetrievedChunk],
) -> list[dict[str, Any]]:
    label_map = {f"C{idx}": chunk for idx, chunk in enumerate(chunks, start=1)}
    citations: list[dict[str, Any]] = []
    for label in valid_labels:
        chunk = label_map[label]
        citations.append(
            {
                "label": label,
                "chunk_id": chunk.chunk_id,
                "filename": chunk.metadata.get("filename", "unknown"),
                "snippet": chunk.text[:200],
                "score": round(float(chunk.score), 4),
            }
        )
    return citations


def answer_question(
    question: str,
    role: str = "employee",
    mode: str = "hybrid",
    k: int = config.DEFAULT_TOP_K,
    category: str | None = None,
) -> AnswerResult:
    """Retrieve authorized context, generate cited answer, and enforce abstention."""
    start = time.perf_counter()
    cleaned_q = question.strip()
    if not cleaned_q:
        return AnswerResult(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
            abstained=True,
            reason="empty_question",
        )

    retrieval = retrieve(
        query=cleaned_q,
        mode=mode,
        k=k,
        category=category,
        role=role,
    )
    if not retrieval.chunks:
        return AnswerResult(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
            abstained=True,
            reason="no_relevant_chunks",
        )

    context_blocks = format_context_blocks(retrieval.chunks)
    user_prompt = USER_TEMPLATE.format(
        context_blocks=context_blocks,
        question=cleaned_q,
    )

    llm = _get_llm()
    response = llm.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]
    )
    raw_answer = str(response.content).strip()
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

    if raw_answer == "INSUFFICIENT_EVIDENCE" or raw_answer.startswith("INSUFFICIENT_EVIDENCE"):
        return AnswerResult(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            latency_ms=latency_ms,
            abstained=True,
            reason="insufficient_evidence",
        )

    report = validate_citations(raw_answer, retrieval.chunks)
    if not report.is_valid:
        return AnswerResult(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            latency_ms=latency_ms,
            abstained=True,
            reason=(
                "citation_validation_failed: "
                f"invalid={report.invalid_labels}, ungrounded={len(report.ungrounded_claims)}"
            ),
        )

    citations = _build_citation_payload(report.valid_labels, retrieval.chunks)
    return AnswerResult(
        answer=raw_answer,
        citations=citations,
        latency_ms=latency_ms,
        abstained=False,
        reason="ok",
    )
