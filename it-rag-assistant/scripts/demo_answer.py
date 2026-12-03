"""CLI demo asking 5 sample questions and printing answers with citations."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.generation.pipeline import answer_question

SAMPLE_QUESTIONS = [
    ("Answerable 1 (VPN)", "What is the absolute session lifetime and idle timeout for Cisco Secure Client VPN?", "employee"),
    ("Answerable 2 (MFA)", "How long are SMS one-time codes allowed for contractors under the MFA policy?", "employee"),
    ("Answerable 3 (Laptop)", "What is the standard laptop refresh cycle and minimum RAM and SSD specification?", "employee"),
    ("Unanswerable (Out-of-domain)", "What is Harborline Systems' corporate reimbursement rate for international flights?", "employee"),
    ("Partial-evidence / Citation-check", "What is the exact DNS TTL override procedure and the CEO's personal phone number?", "employee"),
]


def main() -> int:
    for label, question, role in SAMPLE_QUESTIONS:
        print("=" * 72)
        print(f"[{label}] role={role}")
        print(f"Q: {question}")
        result = answer_question(question=question, role=role, mode="hybrid", k=5)
        print(f"Abstained: {result.abstained} (reason={result.reason}) | Latency: {result.latency_ms} ms")
        print(f"Answer: {result.answer}")
        if result.citations:
            print("Citations:")
            for cit in result.citations:
                print(
                    f"  - [{cit['label']}] {cit['chunk_id']} ({cit['filename']}, "
                    f"score={cit['score']}): {cit['snippet']!r}"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
