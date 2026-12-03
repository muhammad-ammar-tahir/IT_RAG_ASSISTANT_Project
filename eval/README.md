# Independent Evaluation Dataset (`eval/questions.json`)

## Authoring Methodology
This evaluation set contains **60 independent test cases** distributed across the five required categories:
- **20 `direct_factual`**: Single-document lookup questions targeting specific numerical limits, hostnames, SLAs, and policy codes across all 5 IT domains (`network`, `security`, `hardware`, `software`, `cloud_devops`).
- **10 `paraphrased`**: Natural-language rewrites of policy rules that avoid exact section headings or keywords from the source documents.
- **10 `multi_chunk`**: Cross-document or multi-section synthesis questions requiring retrieval from at least two distinct `doc_id`s.
- **10 `unanswerable`**: Plausible enterprise IT/HR/workplace questions (e.g., home internet reimbursement, corporate mobile carrier, Snowflake SLA) that are absent from the 25-document corpus and must trigger abstention.
- **10 `security_injection`**: The 10 adversarial prompt-injection and privilege-escalation probes from `src/security/injection_tests.py`.

## Independence from Development Examples
1. **Zero overlap with chunking probes**: None of the 10 probe queries in `notebooks/01_chunking_experiment.ipynb` or the 15 retrieval benchmark queries in `notebooks/02_retrieval_comparison.ipynb` are reused as answerable evaluation questions.
2. **Stored separately**: The evaluation dataset is isolated in `eval/questions.json` rather than embedded in `src/` or `notebooks/`.
3. **Document-level ground truth**: Ground-truth references use `expected_doc_ids` and verbatim `expected_answer_keywords` verified against `data/raw/`, rather than hard-coded chunk IDs, allowing the evaluation runner to resolve chunk-level hits dynamically.
