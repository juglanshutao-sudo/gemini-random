# ClaimTracer (`P10`)

- **Project ID**: `claim-tracer--gem7f4a--p10`
- **Batch**: `20261230-gem-7f4a` | **Category**: `E` (AI 与智能体实验) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `claim_tracer.py`

## Overview
Local verifiable RAG & claim-level citation audit workbench combining hybrid BM25 + TF-IDF cosine retrieval, float-normalized numeric contradiction & negation-polarity checks, and XSS-safe HTML audit reports.

## Real-Demand Evidence
LLM-generated technical drafts frequently hallucinate numbers or flip negations while citing plausible passages; teams need an offline deterministic claim-by-claim citation auditor.

## References (>= 3)
- **FActScore (Min et al., EMNLP 2023)** (https://arxiv.org/abs/2305.14251): Zero-LLM local hybrid IR + numeric/negation verifier with interactive HTML audit output
- **RARR / Attributed QA (Gao et al., ACL 2023)** (https://arxiv.org/abs/2210.08726): Added deterministic offline contradiction diagnostics
- **BM25 + Dense/Sparse Hybrid Retrieval (BEIR)** (https://arxiv.org/abs/2104.08663): Implemented pure-Python BM25 + TF-IDF cosine fusion

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed numeric formatting false positives (450.0 == 450 via float normalization across top-k), added negation polarity contradiction detection (not/never/no/cannot), calibrated SUPPORTED threshold, and escaped verdict HTML class.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
