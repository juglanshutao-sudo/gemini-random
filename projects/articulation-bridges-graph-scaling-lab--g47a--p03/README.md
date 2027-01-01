# Graph Bridges & Articulation Points (Tarjan Recursive/Iterative vs Schmidt Chains vs Naive BFS) Lab

- **Batch / Slot**: `20270101-g47a` / `P03`
- **Category**: `F` | **Exploration R&D**: `True` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R1 (c_c6beaa45f42c3826 Algorithm), R2 (c_5a3c5c115a5d329c Benchmark), R3 (c_95b0aaa5a461aff8 Visualization)

## Overview
Empirical graph-connectivity scaling lab comparing recursive Tarjan low-link DFS, stack-safe iterative Tarjan DFS, Schmidt 2013 chain decomposition, and naive edge-deletion BFS across sparse random, ring-of-cycles, and high-degree sparse topologies.

## Verified V2/V3 Highlights
- Sparse ER (E ≈ 2.2V, |V|=2000): Tarjan Rec (AP+Br) 1.1696 ms vs Tarjan Iter (AP+Br) 1.7412 ms vs Schmidt Chains (Br) 2.2796 ms; at |V|=250, Naive BFS (Br, capped) takes 16.9156 ms (136.5x slower than Tarjan Rec 0.1239 ms).
- Ring-of-Cycles Chain (|V|=2000): Tarjan Rec 0.9042 ms, Tarjan Iter 0.9512 ms, Schmidt Chains 1.3142 ms.
- High-Degree Sparse (E ≈ 12V, |V|=2000): Tarjan Rec 4.8972 ms, Tarjan Iter 9.7371 ms, Schmidt Chains 12.2954 ms.

## Benchmark Visualization
![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[NetworkX bridges / articulation_points](https://networkx.org/documentation/stable/reference/algorithms/bridges.html)** — Gap: Implements Chain Decomposition / Tarjan separately without comparative multi-topology latency curves or stack-depth stress tests.
- **[igraph (C graph library)](https://igraph.org/)** — Gap: C-core library without pure-Python pedagogical comparison of iterative vs recursive low-link DFS overhead.
- **[Schmidt (2013) Simple Test on 2-Vertex- and 2-Edge-Connectivity](https://doi.org/10.1016/j.ipl.2013.01.016)** — Gap: Theoretical paper; this lab implements and empirically benchmarks chain decomposition directly against Tarjan and Naive BFS.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
