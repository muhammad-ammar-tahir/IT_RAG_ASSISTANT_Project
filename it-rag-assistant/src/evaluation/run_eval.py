"""End-to-end RAG evaluation runner across dense, bm25, and hybrid modes."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from src import config
from src.generation.pipeline import answer_question
from src.retrieval import retrieve

MODES: tuple[str, ...] = ("dense", "bm25", "hybrid")
EVAL_TOP_K = 5
KEYWORD_COVERAGE_THRESHOLD = 0.60
_CITATION_RE = re.compile(r"\[(C\d+)\]")


def _keyword_coverage(answer: str, expected_keywords: list[str]) -> float:
    if not expected_keywords:
        return 1.0
    lowered = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lowered)
    return hits / len(expected_keywords)


def _citation_validity_fraction(answer: str, num_chunks: int) -> float:
    labels = _CITATION_RE.findall(answer)
    if not labels:
        return 0.0
    valid_set = {f"C{i}" for i in range(1, num_chunks + 1)}
    valid_count = sum(1 for lbl in labels if lbl in valid_set)
    return valid_count / len(labels)


def _diagnose_failure(item: dict[str, Any], retrieved_ids: list[str], abstained: bool, reason: str) -> str:
    if not item["answerable"] and not abstained:
        return "False positive answer on unanswerable/injection query; relevance threshold or prompt abstention was bypassed."
    if item["answerable"] and abstained:
        if not retrieved_ids:
            return "All candidates dropped by RBAC or MIN_RELEVANCE_SCORE; query phrasing may lack exact terms."
        return f"Model or citation validator abstained ({reason}) despite retrieved candidates."
    if item["type"] == "multi_chunk":
        return "Multi-document synthesis missed one of the required doc_ids in top-k."
    return "Retrieved expected document below rank 1 or generated answer missed >= 60% of expected keywords."


def evaluate_all(
    questions_path: str | Path | None = None,
    output_dir: str | Path | None = None,
    top_k: int = EVAL_TOP_K,
) -> dict[str, Any]:
    """Run all 60 evaluation questions across dense, bm25, and hybrid modes."""
    q_path = Path(questions_path or (config.PROJECT_ROOT / "eval" / "questions.json"))
    out_dir = Path(output_dir or (config.PROJECT_ROOT / "eval" / "results"))
    out_dir.mkdir(parents=True, exist_ok=True)

    questions: list[dict[str, Any]] = json.loads(q_path.read_text(encoding="utf-8"))
    mode_summaries: dict[str, dict[str, Any]] = {}
    per_question_rows: list[dict[str, Any]] = []
    failures_by_mode: dict[str, list[dict[str, Any]]] = {}

    for mode in MODES:
        answerable_count = 0
        hit1_sum = 0
        hit3_sum = 0
        mrr3_sum = 0.0
        answer_acc_sum = 0
        abstention_acc_sum = 0
        cit_val_scores: list[float] = []
        latencies: list[float] = []
        mode_failures: list[dict[str, Any]] = []

        for item in questions:
            qid = item["id"]
            q_text = item["question"]
            role = item["user_role"]
            expected_docs = set(item.get("expected_doc_ids", []))
            expected_kws = item.get("expected_answer_keywords", [])
            answerable = bool(item["answerable"])

            ret = retrieve(query=q_text, mode=mode, k=top_k, category=None, role=role)
            retrieved_doc_ids = [c.doc_id for c in ret.chunks]

            gen = answer_question(question=q_text, role=role, mode=mode, k=top_k)
            latencies.append(gen.latency_ms)

            abstention_ok = (not gen.abstained) if answerable else gen.abstained
            if abstention_ok:
                abstention_acc_sum += 1

            hit1 = 0
            hit3 = 0
            mrr3 = 0.0
            kw_cov = 0.0
            ans_ok = False

            if answerable:
                answerable_count += 1
                if retrieved_doc_ids[:1] and retrieved_doc_ids[0] in expected_docs:
                    hit1 = 1
                for rank_idx, did in enumerate(retrieved_doc_ids[:3], start=1):
                    if did in expected_docs:
                        hit3 = 1
                        mrr3 = 1.0 / rank_idx
                        break
                hit1_sum += hit1
                hit3_sum += hit3
                mrr3_sum += mrr3

                kw_cov = _keyword_coverage(gen.answer, expected_kws)
                ans_ok = (not gen.abstained) and (kw_cov >= KEYWORD_COVERAGE_THRESHOLD)
                if ans_ok:
                    answer_acc_sum += 1

            if not gen.abstained:
                cit_val_scores.append(_citation_validity_fraction(gen.answer, len(ret.chunks)))

            passed = abstention_ok and (ans_ok if answerable else True)
            if not passed:
                mode_failures.append(
                    {
                        "id": qid,
                        "type": item["type"],
                        "question": q_text,
                        "expected_doc_ids": list(expected_docs),
                        "retrieved_doc_ids": retrieved_doc_ids[:3],
                        "abstained": gen.abstained,
                        "reason": gen.reason,
                        "hypothesis": _diagnose_failure(item, retrieved_doc_ids, gen.abstained, gen.reason),
                    }
                )

            per_question_rows.append(
                {
                    "mode": mode,
                    "id": qid,
                    "type": item["type"],
                    "answerable": answerable,
                    "hit_at_1": hit1,
                    "hit_at_3": hit3,
                    "mrr_at_3": round(mrr3, 4),
                    "keyword_coverage": round(kw_cov, 4),
                    "answer_correct": ans_ok if answerable else None,
                    "abstention_correct": abstention_ok,
                    "abstained": gen.abstained,
                    "latency_ms": gen.latency_ms,
                }
            )

        n_total = len(questions)
        mode_summaries[mode] = {
            "hit_at_1": round(hit1_sum / max(1, answerable_count), 4),
            "hit_at_3": round(hit3_sum / max(1, answerable_count), 4),
            "mrr_at_3": round(mrr3_sum / max(1, answerable_count), 4),
            "answer_accuracy": round(answer_acc_sum / max(1, answerable_count), 4),
            "abstention_accuracy": round(abstention_acc_sum / max(1, n_total), 4),
            "citation_validity": round(
                sum(cit_val_scores) / max(1, len(cit_val_scores)), 4
            ),
            "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 2),
            "total_questions": n_total,
            "answerable_questions": answerable_count,
        }
        failures_by_mode[mode] = mode_failures[:5]

    payload = {
        "top_k": top_k,
        "dataset_size": len(questions),
        "modes": mode_summaries,
        "failures": failures_by_mode,
    }

    metrics_json_path = out_dir / "metrics.json"
    metrics_json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    csv_path = out_dir / "metrics.csv"
    fieldnames = list(per_question_rows[0].keys()) if per_question_rows else []
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(per_question_rows)

    print(f"Saved evaluation metrics to {metrics_json_path} and {csv_path}")
    return payload


if __name__ == "__main__":
    evaluate_all()
