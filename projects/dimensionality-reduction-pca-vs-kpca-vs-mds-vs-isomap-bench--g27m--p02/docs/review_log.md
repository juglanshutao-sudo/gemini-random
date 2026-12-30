# Adversarial Review & V2 Remediation Log (P02)

- **Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical).
- **Key Findings**:
  1. V1 Isomap used pure-Python Dijkstra while PCA/KPCA/MDS used BLAS/LAPACK (language-speed apples-to-oranges bias).
  2. V1 single-seed run lacked uncertainty bars and duplicated symmetric k-NN edges.
- **V2 Remediations**:
  1. Switched Isomap shortest paths to compiled `scipy.sparse.csgraph.shortest_path` with deduplicated k-NN adjacency.
  2. Added 5-seed evaluation with mean ± std error bars and warmup + 5 timing repeats; visually re-verified `assets/benchmark.png`.
