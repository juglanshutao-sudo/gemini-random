# Independent Adversarial Review — P04 (`hnsw-vs-ivf-ann-recall-lab--g3c9--p04`)

- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Audit Scope**: Implementation correctness, baseline fairness, edge-case counterexamples, and regression coverage.

## Key Findings (Wave 2 Audit)
1. **Fairness Reviewer**: Flagged uncharged `L*b` hyperplane projections in `LSHRandomHyperplane.search`, suboptimal `LSH b` bucket sparsity, and single-axis reporting obscuring pure-Python vs BLAS wall-clock overhead.
2. **Math/Code Reviewer**: Caught `ExactBruteForce.search` `np.argpartition` crash when `k == len(base)`, silent `nlist-1` cap in `IVFFlat.search` when `nprobe == nlist`, and double-counting `d_ep` in `HNSWGraph`.
3. **Stats/Counterexamples Reviewer**: Added boundary-condition tests for `k == N` and `nprobe == nlist` guaranteeing 100% recall.

## V2 Remediation Applied
- Fixed `ExactBruteForce.search` `k == len(base)` boundary and `IVFFlat.search` `nprobe == nlist` full-scan exactness.
- Charged `L*b` hyperplane dot products in LSH eval accounting, tuned `b=6`, deduplicated `d_ep` in HNSW, and generated dual-panel `results/ann_pareto.png` (visually verified via `view_file`).

## Post-Fix Verification
- Automated test suite (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual check status: `verified_via_view_file`
