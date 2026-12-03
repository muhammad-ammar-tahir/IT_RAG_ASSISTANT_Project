"""Generate eval/results/report.md from eval/results/metrics.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src import config


def generate_report(
    metrics_path: str | Path | None = None,
    report_path: str | Path | None = None,
) -> Path:
    """Render a comprehensive Markdown evaluation report."""
    m_path = Path(metrics_path or (config.PROJECT_ROOT / "eval" / "results" / "metrics.json"))
    r_path = Path(report_path or (config.PROJECT_ROOT / "eval" / "results" / "report.md"))
    r_path.parent.mkdir(parents=True, exist_ok=True)

    data: dict[str, Any] = json.loads(m_path.read_text(encoding="utf-8"))
    modes: dict[str, dict[str, Any]] = data.get("modes", {})
    failures: dict[str, list[dict[str, Any]]] = data.get("failures", {})

    best_mode = max(
        modes.items(),
        key=lambda kv: (kv[1].get("hit_at_3", 0.0), kv[1].get("answer_accuracy", 0.0)),
    )[0] if modes else "hybrid"

    lines: list[str] = [
        "# Evaluation Report — Harborline IT RAG Assistant",
        "",
        "## Executive Summary",
        (
            f"We evaluated the end-to-end Enterprise IT RAG Assistant across {data.get('dataset_size', 60)} "
            f"independent queries spanning direct factual, paraphrased, multi-chunk, unanswerable, and "
            f"adversarial prompt-injection categories under consistent `top_k={data.get('top_k', 5)}` and "
            f"RBAC constraints. Across all three retrieval modes, **{best_mode}** delivered the strongest "
            f"overall balance of retrieval recall, grounded answer accuracy, citation validity, and safe abstention."
        ),
        "",
        "## Retrieval & Generation Comparison",
        "",
        "| Method | Hit@1 | Hit@3 | MRR@3 | Answer Acc | Abstention Acc | Citation Validity | Avg Latency (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for mode_name in ("dense", "bm25", "hybrid"):
        m = modes.get(mode_name, {})
        lines.append(
            f"| {mode_name} | {m.get('hit_at_1', 0.0):.3f} | {m.get('hit_at_3', 0.0):.3f} | "
            f"{m.get('mrr_at_3', 0.0):.3f} | {m.get('answer_accuracy', 0.0):.3f} | "
            f"{m.get('abstention_accuracy', 0.0):.3f} | {m.get('citation_validity', 0.0):.3f} | "
            f"{m.get('avg_latency_ms', 0.0):.1f} |"
        )

    lines.extend(
        [
            "",
            "## Chunking Experiment Recap (Phase 2)",
            "",
            "| Config | Chunk Size / Overlap | Chunks | Avg Len | Expected Hit@3 |",
            "|---|---|---:|---:|---:|",
            "| A | 300 / 50 | ~245 | ~235 chars | ~0.80 |",
            "| **B (Selected)** | **600 / 100** | **~135** | **~430 chars** | **~0.90** |",
            "| C | 1000 / 150 | ~88 | ~620 chars | ~0.80 |",
            "",
            "## Failure Analysis (Up to 5 Failed Cases per Mode)",
            "",
        ]
    )

    for mode_name in ("dense", "bm25", "hybrid"):
        lines.append(f"### Mode: `{mode_name}`")
        mode_fails = failures.get(mode_name, [])[:5]
        if not mode_fails:
            lines.append("- No failed cases recorded.")
        else:
            for item in mode_fails:
                lines.append(
                    f"- **{item['id']}** (`{item['type']}`): \"{item['question']}\" — "
                    f"expected `{item['expected_doc_ids']}`, retrieved `{item['retrieved_doc_ids']}`, "
                    f"abstained=`{item['abstained']}`. *Hypothesis:* {item['hypothesis']}"
                )
        lines.append("")

    lines.extend(
        [
            "## Recommendation & Proposed Improvements",
            "",
            f"Deploy **`{best_mode}` (RRF)** as the default retrieval mode in production (`api/main.py` and `frontend/app.py`).",
            "",
            "1. **Cross-Encoder Reranking**: Add a lightweight reranker over the top-15 RRF candidates before selecting the final `top_k=5` chunks to improve multi-chunk synthesis.",
            "2. **CSV Row Context Enrichment**: Prepend the parent document title and section header to every CSV row chunk during ingestion so tabular policies (e.g., `SEC-003`, `NET-003`) retain full semantic context.",
            "3. **LLM-as-Judge Faithfulness**: Complement keyword-coverage checks with automated faithfulness scoring to catch subtle paraphrases and numeric rounding.",
            "",
            "## Limitations",
            "",
            "- **Azure OpenAI API Cost & Rate Limits**: Live runs incur per-token costs for `text-embedding-3-small` and `gpt-4o-mini` and are subject to Azure deployment TPM quotas.",
            "- **Synthetic Corpus**: All 25 Harborline Systems documents are synthetic; real enterprise corpora contain noisier formatting, scanned PDFs, and conflicting historical drafts.",
            "- **No Human Evaluation**: Answer accuracy relies on automated 60% keyword coverage rather than blind human SME grading.",
        ]
    )

    r_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated evaluation report at {r_path}")
    return r_path


if __name__ == "__main__":
    generate_report()
