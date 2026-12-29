# AdaptiveChunk Lab (`P11`)

- **Project ID**: `adaptive-chunk-lab--gem7f4a--p11`
- **Batch**: `20261230-gem-7f4a` | **Category**: `E` (AI 与智能体实验) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `adaptive_chunk_lab.py`

## Overview
Exploratory IR benchmark comparing Fixed-Window, Sliding-Overlap, Semantic-Boundary, and Structure-Aware Hierarchical chunking on 3-seed heterogeneous technical QA corpora with exact character-offset provenance and paired bootstrap 95% CIs.

## Exploratory Verdict
- **Official Verdict**: `仅部分获得支持`
- **Independent Reviewers**: 3 (Problem & Literature / Method & Implementation / Reproduction & Counterexamples)

## References (>= 3)
- **Dense Passage Retrieval / Chunking Ablations (Karpukhin et al.)** (https://arxiv.org/abs/2004.04906): Controlled comparison across heterogeneous tables, code blocks, and nested headings
- **LlamaIndex / LangChain Semantic Chunking Benchmarks** (https://docs.llamaindex.ai/): Added reproducible exact-span provenance & paired bootstrap CIs
- **BEIR Information Retrieval Benchmark (Thakur et al.)** (https://arxiv.org/abs/2104.08663): Added atomic table/code split rate & index overhead ceiling metrics

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Addressed all 3 independent reviewers: eliminated cross-section boilerplate leakage, expanded docs to 6 sections with realistic distractors, replaced 35% token overlap with exact character-offset provenance (>=60%), fixed oversized prose subdivision & small-section packing in structure_hier, and fixed plot label overlap. V2 verdict: 仅部分获得支持 (at 80w-140w, structure_hier beats sliding_overlap by +0.1541 NDCG@5 [80w] and +0.1250 Recall@3 [140w] with 0.00 atomic split & 1.00x overhead, while fixed_win matches Recall@3 at 140w-220w at the cost of 0.40-1.00 atomic fragmentation).
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
