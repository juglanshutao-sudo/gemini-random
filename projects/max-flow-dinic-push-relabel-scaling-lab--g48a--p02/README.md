# Maximum Flow 4-Algorithm Scaling Lab (Dinic vs Push-Relabel vs Capacity Scaling)

- **Batch / Slot**: `20270101-g48a` / `P02`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Pure-Python empirical scaling lab comparing Edmonds-Karp, Iterative Dinic, Push-Relabel (FIFO, no gap heuristic), and Capacity Scaling across Layered Flow DAGs, Sparse Random Networks, and Mixed-Scale High-Capacity Networks.

## Key Verified V2 Highlights

- Layered Flow DAG (n=220): Iterative Dinic (3.5589 ms [3.5314, 3.9154]) is 4.3x faster than Capacity Scaling (15.4709 ms), 6.9x faster than Edmonds-Karp (24.5508 ms), and 25.7x faster than bare Push-Relabel FIFO (91.6017 ms).
- Sparse Random Network (n=220, E~4V): Capacity Scaling (2.1244 ms), Edmonds-Karp (2.3165 ms), and Dinic (3.4472 ms) stay tightly clustered while bare FIFO Push-Relabel exhibits heavy tail variance (p75=176.3448 ms).
- Mixed-Scale High-Capacity (n=220): Dinic (5.3645 ms) and Capacity Scaling (5.8056 ms) decisively outperform Edmonds-Karp (14.3435 ms) and bare Push-Relabel FIFO (130.6536 ms).

## V2 Benchmark Visualization

![V2 Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- **[OR-Tools SimpleMaxFlow](https://github.com/google/or-tools)**: Production C++ push-relabel solver; does not provide side-by-side algorithmic scaling benchmarks against Dinic, Edmonds-Karp, and Capacity Scaling.
- **[NetworkX maximum_flow](https://github.com/networkx/networkx)**: Includes multiple max-flow algorithms but lacks a reproducible multi-topology high-capacity scaling suite with true IQR log-scale plots.
- **[LEMON Graph Library](https://lemon.cs.elte.hu/)**: C++ template library without zero-dependency Python benchmarks contrasting bare FIFO Push-Relabel against Iterative Dinic on layered DAGs.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
