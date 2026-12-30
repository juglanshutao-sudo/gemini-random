# RAG Retrieval Lab: BM25 vs Bi-Encoder vs HyDE vs ColBERT MaxSim

- **批次 / 槽位**: `20261230-g9k4` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/retrieval_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Multi-concept retrieval simulator comparing BM25, Dense Bi-Encoder, HyDE hypothetical-document expansion, and ColBERT late-interaction MaxSim on MRR and Recall@3.

## 核心机制

Four-arm retrieval engine including HyDE scoring, unique multi-concept (c1, c2) document pairs, tie-aware expected_rank MRR computation, and empty-vector guards.

## V2–V3 实测结果与验收结论

ColBERT-MaxSim MRR=1.000, R@3=1.000 vs BM25 MRR=0.520, R@3=0.850 vs Bi-Encoder MRR=0.402, R@3=0.475 vs HyDE MRR=0.360, R@3=0.400 (all V2 tests PASS).

## V2 独立对抗评审整改摘要

- Implemented true HyDE retrieval scoring arm to match project slug and added empty-vector guards.
- Enforced unique (c1, c2) concept pairs and tie-aware expected_rank evaluation.

## 参考项目与文献

- https://arxiv.org/abs/2004.12832
- https://github.com/stanford-futuredata/colbert
- https://github.com/lightonai/pylate
- https://github.com/rawat2511/rag
