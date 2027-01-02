# Graph Coloring Quality & Scaling Lab (Greedy, Welsh-Powell, DSATUR, Exact B&B)

- **Batch / Slot**: `20270101-g48a` / `P03`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Pure-Python empirical lab evaluating both runtime scaling and chromatic quality (colors used) across Greedy Sequential, Welsh-Powell, DSATUR Heuristic, and Exact DSATUR Branch-and-Bound over Sparse ER Random, 4-Partite Clustered, and Interleaved Bipartite graphs.

## Key Verified V2 Highlights

- 4-Partite Clustered (n=84, chi<=4): DSATUR Heuristic recovers exact 4.0 mean colors in 0.4650 ms, whereas Welsh-Powell uses 8.8 colors (0.1264 ms) and Greedy Sequential degrades to 10.8 colors (0.1108 ms).
- Interleaved Bipartite (n=84, chi=2): DSATUR achieves exact 2.0 colors (0.4597 ms) vs. Welsh-Powell 2.4 colors and Greedy 4.8 colors.
- Sparse ER Random (n=36): Exact DSATUR B&B finds optimal 4.0 mean colors in 0.2562 ms [0.2404, 0.4457] vs. DSATUR Heuristic 4.4 colors (0.0932 ms) and Greedy 5.4 colors.

## V2 Benchmark Visualization

![V2 Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- **[NetworkX greedy_color](https://github.com/networkx/networkx)**: Offers heuristic strategies (largest_first, DSATUR) but lacks exact branch-and-bound ground-truth chromatic verification and paired runtime-vs-quality plots.
- **[OR-Tools CP-SAT](https://github.com/google/or-tools)**: General CP solver without lightweight, self-contained DSATUR vs. Welsh-Powell vs. Greedy chromatic-gap benchmarks on adversarial bipartite graphs.
- **[DSATUR (Brélaz 1979) Reference Implementations](https://dl.acm.org/doi/10.1145/359094.359101)**: Classic algorithm papers lack modern reproducible multi-regime Python testbeds measuring both wall-time IQR and exactness rate.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
