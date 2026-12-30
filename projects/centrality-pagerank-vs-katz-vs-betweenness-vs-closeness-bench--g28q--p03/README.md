# Network Centrality Benchmark (PageRank / Katz / Brandes Betweenness / Harmonic Closeness)

- **Batch / Slot**: `20261231-g28q` / `P03`
- **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/benchmark.py`

## Overview
Graph centrality benchmark comparing CSR-vectorized PageRank and exact Katz fixed-point against Brandes Betweenness and Harmonic Closeness across Barabasi-Albert, Barbell, and SBM-Broker topologies.

## Core Mechanism
Exact Katz linear fixed-point c = alpha A^T c + beta verified against np.linalg.solve, CSR sparse matrix iteration, edge deduplication, and Spearman rank-agreement analysis up to n=320.

## Key Empirical / Functional Findings
On BA(120), PageRank aligns closely with Betweenness (Spearman rho=0.92), but on Barbell all three non-betweenness measures anti-correlate (-0.57 to -0.58) because cliques outrank bridge nodes. On SBM_Broker, Closeness best tracks brokerage (0.87 vs PageRank 0.55, Katz 0.46).

## Benchmark Visual
![Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- https://github.com/networkx/networkx/blob/main/networkx/algorithms/centrality/betweenness.py
- https://github.com/Jevi-Waugh/Fast-Computation-of-User-Centrality-Measures-in-Facebook-Networks
- https://github.com/networkx/networkx

**Gap Analysis**: Compared against NetworkX centrality modules and Facebook centrality benchmarks, this project contrasts algebraic spectral measures against shortest-path brokerage across structurally adversarial Barbell and SBM-Broker graphs.

## Verification & Independent Review
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
