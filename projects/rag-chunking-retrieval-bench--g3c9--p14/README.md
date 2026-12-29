# P14 · RAG Chunking & Hybrid Retrieval Benchmark (BM25 vs Truncated-LSA vs RRF)

- **Batch**: `20261230-g3c9` | **Category**: `E` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Self-contained RAG evaluation harness benchmarking Fixed-Window, Sentence-Aware, and Recursive-Markdown chunkers across BM25, Truncated-LSA dense retrieval, and Hybrid RRF.

## Core Mechanism
Technical-identifier-preserving tokenizer (`=`, `@`, `.`), genuine truncated SVD/LSA (`dim=6`), and zero-score-filtered Reciprocal Rank Fusion (`rrf_fuse`).

## Key Results & Verification
- Across all 3 chunking strategies (`fixed_window`, `sentence_aware`, `recursive_markdown`), BM25 achieves `MRR@5 = 1.0000`, `Recall@5 = 1.0000`, `NDCG@5 = 1.0000`.
- Hybrid RRF improves `sentence_aware` dense retrieval from `MRR@5 = 0.8889` (`NDCG@5 = 0.9180`) up to `MRR@5 = 0.9444` (`NDCG@5 = 0.9590`), and returns `[]` cleanly on out-of-vocabulary queries.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/rag_bench.py`

## Verified References
- https://github.com/dorianbrown/rank_bm25
- https://github.com/beir-cellar/beir
- https://github.com/run-llama/llama_index

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
