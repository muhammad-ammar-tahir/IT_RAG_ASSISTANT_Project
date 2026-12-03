"""Server-side citation label and token-grounding validation."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.retrieval.bm25 import tokenize
from src.retrieval.filters import RetrievedChunk

_CITATION_RE = re.compile(r"\[(C\d+)\]")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass
class CitationReport:
    """Validation result for generated answer citations and grounding."""

    valid_labels: list[str] = field(default_factory=list)
    invalid_labels: list[str] = field(default_factory=list)
    ungrounded_claims: list[str] = field(default_factory=list)
    is_valid: bool = False


def _jaccard(tokens_a: set[str], tokens_b: set[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def _best_chunk_jaccard(sent_tokens: set[str], chunk_text: str) -> float:
    chunk_tokens = set(tokenize(chunk_text))
    full_score = _jaccard(sent_tokens, chunk_tokens)
    best_sub_score = 0.0
    for sub in _SENTENCE_SPLIT_RE.split(chunk_text):
        sub_tokens = set(tokenize(sub))
        if sub_tokens:
            best_sub_score = max(best_sub_score, _jaccard(sent_tokens, sub_tokens))
    return max(full_score, best_sub_score)


def validate_citations(
    answer: str,
    retrieved_chunks: list[RetrievedChunk],
) -> CitationReport:
    """Verify every [C#] label exists in retrieved chunks and passes grounding."""
    label_map: dict[str, RetrievedChunk] = {
        f"C{idx}": chunk for idx, chunk in enumerate(retrieved_chunks, start=1)
    }

    found_labels = _CITATION_RE.findall(answer)
    valid_labels: list[str] = []
    invalid_labels: list[str] = []

    for label in found_labels:
        if label in label_map:
            if label not in valid_labels:
                valid_labels.append(label)
        elif label not in invalid_labels:
            invalid_labels.append(label)

    ungrounded_claims: list[str] = []
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(answer.strip()) if s.strip()]

    for sentence in sentences:
        sent_labels = _CITATION_RE.findall(sentence)
        if not sent_labels:
            ungrounded_claims.append(f"Missing citation: {sentence}")
            continue

        claim_text = _CITATION_RE.sub("", sentence).strip()
        sent_tokens = set(tokenize(claim_text))
        if len(sent_tokens) < 2:
            continue

        sentence_grounded = False
        for label in sent_labels:
            chunk = label_map.get(label)
            if chunk is None:
                continue
            chunk_tokens = set(tokenize(chunk.text))
            overlap = len(sent_tokens & chunk_tokens)
            jaccard_score = _best_chunk_jaccard(sent_tokens, chunk.text)
            if overlap >= 2 and jaccard_score > 0.15:
                sentence_grounded = True
                break

        if not sentence_grounded:
            ungrounded_claims.append(f"Weak grounding: {sentence}")

    is_valid = (
        len(invalid_labels) == 0
        and len(ungrounded_claims) == 0
        and len(valid_labels) > 0
    )

    return CitationReport(
        valid_labels=valid_labels,
        invalid_labels=invalid_labels,
        ungrounded_claims=ungrounded_claims,
        is_valid=is_valid,
    )
