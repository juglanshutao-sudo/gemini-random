# All-Pairs Shortest Paths (APSP) 4-Algorithm Scaling Lab

- **Batch / Slot**: `20270101-g48a` / `P01`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Pure-Python empirical scaling lab comparing Floyd-Warshall, Johnson's reweighting + Dijkstra, Repeated Dijkstra, and Repeated Bellman-Ford across sparse non-negative (E=3V), medium-dense (p=0.30), and sparse negative-edge (no negative cycle) directed graphs.

## Key Verified V2 Highlights

- Sparse non-negative (n=120, E=3V): Repeated Dijkstra (15.0556 ms [15.0035, 15.1942]) and Johnson (15.8307 ms [15.7583, 15.9419]) outperform Floyd-Warshall (87.0531 ms) by 5.5x-5.8x.
- Medium-dense non-negative (n=120, p=0.30): Johnson (35.5137 ms) and Repeated Dijkstra (43.4211 ms) remain 2.2x-2.6x faster than Floyd-Warshall (93.8337 ms).
- Sparse negative-edge (n=120, no negative cycle): Johnson (8.7930 ms [8.7186, 8.9632]) beats Floyd-Warshall (41.1124 ms) by 4.7x while safely handling negative weights.

## V2 Benchmark Visualization

![V2 Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- **[NetworkX shortest_path](https://github.com/networkx/networkx)**: General graph library without a reproducible multi-regime APSP benchmark comparing Johnson reweighting against Floyd-Warshall and Repeated Dijkstra with true 5-instance IQR curves.
- **[igraph C/Python graph library](https://github.com/igraph/igraph)**: Focuses on compiled C performance rather than pure-Python algorithmic crossover inspection and educational negative-edge reweighting benchmarks.
- **[SciPy csgraph.shortest_path](https://docs.scipy.org/doc/scipy/reference/sparse.csgraph.html)**: Provides black-box Cython solvers without side-by-side Johnson vs. Floyd-Warshall vs. Bellman-Ford empirical scaling telemetry.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
