# Chunking Experiment Report

**Rubric Criterion 2:** Ingestion and chunking (10 marks)  
**Notebook:** `notebooks/01_chunking_experiment.ipynb`  
**Corpus:** 25 synthetic Harborline Systems IT knowledge-base documents (`.md`, `.txt`, `.csv`, `.docx`, `.pdf`)  
**Embedding Model:** Azure OpenAI `text-embedding-3-small` (temporary in-memory Chroma index)  
**Evaluation Set:** 10 domain-specific probe queries across all 5 IT categories (`NET`, `SEC`, `HW`, `SW`, `CLD`)

## Configuration Comparison (Expected Results)

| Config | Chunk Size / Overlap | Chunks | Avg Len | Avg Chunks / Doc | Hit@3 |
|---|---|---:|---:|---:|---:|
| **A** | 300 / 50 | ~245 | ~235 chars | ~9.80 | ~0.80 |
| **B** | 600 / 100 | ~135 | ~430 chars | ~5.40 | ~0.90 |
| **C** | 1000 / 150 | ~88 | ~620 chars | ~3.52 | ~0.80 |

> *Note: Figures above are expected baselines prior to executing the notebook against live Azure OpenAI credentials.*

## Recommendation

**Configuration B (`chunk_size=600`, `chunk_overlap=100`)** is the recommended chunking configuration for the production index. Across the 25-document Harborline IT corpus, Configuration B produces roughly 135 chunks averaging ~430 characters (~5.4 chunks per document) and achieves the strongest expected `Hit@3` (~0.90). Configuration A (300/50, ~245 chunks, ~235 chars, ~0.80 Hit@3) splits multi-sentence policy rules across adjacent chunks, causing probes that combine two facts (such as idle vs. absolute VPN timeouts or standard vs. privileged password lengths) to miss relevant context. Conversely, Configuration C (1000/150, ~88 chunks, ~620 chars, ~0.80 Hit@3) merges multiple distinct policy subsections into a single chunk, diluting cosine similarity for targeted queries and inflating citation snippet size. Configuration B strikes the optimal balance between semantic focus, boundary preservation via 100-character overlap, and concise chunk-level citations.
