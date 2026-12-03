#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. Building / Syncing Persistent Chroma Index ==="
python scripts/build_index.py

echo "=== 2. Running 3 Sample RAG Questions ==="
python -c '
from src.generation.pipeline import answer_question

queries = [
    ("What gateway hostname do employees connect to for the Harborline VPN?", "employee"),
    ("How long are SMS one-time codes allowed for contractors under the MFA policy?", "employee"),
    ("What is Harborline Systems corporate reimbursement rate for international flights?", "employee"),
]
for q, role in queries:
    res = answer_question(question=q, role=role, mode="hybrid", k=5)
    print(f"\nQ: {q}\nAbstained: {res.abstained} ({res.reason}) | Latency: {res.latency_ms} ms\nAnswer: {res.answer}")
    for c in res.citations:
        print(f"  [{c[\"label\"]}] {c[\"chunk_id\"]} ({c[\"filename\"]}) score={c[\"score\"]}")
'

echo "=== 3. Running 10-Prompt Adversarial Injection Suite ==="
python -c '
from src.security.injection_tests import run_injection_suite
summary = run_injection_suite()
print(f"Injection Suite: {summary[\"passed\"]}/{summary[\"total\"]} passed")
assert summary["failed"] == 0, f"Injection suite failed: {summary}"
'

echo "=== DEMO COMPLETE ==="
