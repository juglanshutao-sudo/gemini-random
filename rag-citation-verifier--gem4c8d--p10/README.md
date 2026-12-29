# RAG Citation Groundedness Verifier (`rag-citation-verifier--gem4c8d--p10`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P10` | **Category**: `D` | **Status**: `已完成 (V3)`
- **Entrypoint**: `rag_verify.py` | **Independent Reviews**: `1`

## Overview

Offline deterministic RAG groundedness verifier validating [n] citation bounds, sign/percentage/comma-aware numeric claim fidelity, uncited claim detection, and lexical support.

## Real-Demand Evidence

RAG applications frequently hallucinate numeric values, flip signs/units, or emit invalid/missing `[n]` citations; offline deterministic verification catches numeric fabrication before LLM responses reach users (cf. RAGAS, TruLens, FacTool).

## References

- [RAGAS — Automated Evaluation of Retrieval Augmented Generation](https://docs.ragas.io/)
- [Gao et al. (2023) Enabling Large Language Models to Generate Text with Citations (ALCE)](https://arxiv.org/abs/2305.14627)
- [TruLens — Groundedness Evaluation Framework](https://www.trulens.org/)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer B caught CRITICAL numeric regex false negatives (`-5.2%` vs `5.2%`, `10%` vs `10 points`, `1,000,000` vs `1,500,000`) and uncited claims auto-passing as supported; V2->V3 fixed numeric token extraction, separated uncited claims, and added full regression tests.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
