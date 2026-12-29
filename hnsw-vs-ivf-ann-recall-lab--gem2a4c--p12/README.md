# ANN Recall@10 vs Distance-Eval Budget in 32D Clustered & Uniform Embeddings Lab

- **Project ID**: `hnsw-vs-ivf-ann-recall-lab--gem2a4c--p12`
- **Batch**: `20261230-gem-2a4c` (`P12`, Category `E`)
- **Entrypoint**: `ann_lab.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `3`

## Summary
8-seed exploratory benchmark (N=2500, 32D, 60 queries/seed) comparing IVF-Flat, NSW Graph, and Random-Projection LSH on clustered vs uniform isotropic embeddings at matched evaluation budgets.

## Official Scientific Verdict
**`部分成立`** (3 independent reviewers audited code, fairness, and `results.json`; visual chart verified in `benchmark_plot.png`).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: All 3 Independent Reviewers (A, B, C) flagged 3x unmatched eval budgets across methods, missing LSH projection dot-product accounting, fixed NSW entry=0, and docstring N=3000 vs code N=2500 mismatch.
- **V3**: Aligned docstring & code (N=2500, 8 seeds), isolated per-algorithm RNGs, included LSH projection dot-products in eval cost, and matched budgets (~11%-15% clustered). Re-ran 8 seeds: H1 still falsified on 12 tight clusters (LSH 0.9996 vs IVF 0.9940, NSW 0.9002), while H2 strongly holds (IVF drops -0.4905 on uniform 32D; NSW wins uniform at 0.7890 vs LSH 0.3694). Verdict: 部分成立.

## Authoritative References
- [Malkov & Yashunin (2020) Efficient and Robust Approximate Nearest Neighbor Search Using HNSW Graphs, IEEE TPAMI](https://arxiv.org/abs/1603.09320)
- [Johnson, Douze & Jégou (2019) Billion-Scale Similarity Search with GPUs (FAISS / IVF), IEEE TBD](https://arxiv.org/abs/1702.08734)
- [Aumüller, Bernhardsson & Faithfull (2020) ANN-Benchmarks: A Benchmarking Tool for Approximate Nearest Neighbor Algorithms, Information Systems](https://arxiv.org/abs/1807.05614)
