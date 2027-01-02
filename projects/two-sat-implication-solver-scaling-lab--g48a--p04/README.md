# 2-SAT Implication & Solver Scaling Lab (Tarjan SCC, Kosaraju SCC, DPLL, Papadimitriou)

- **Batch / Slot**: `20270101-g48a` / `P04`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Pure-Python empirical scaling lab contrasting linear-time implication-graph SCC solvers (Iterative Tarjan & Iterative Kosaraju) against Iterative DPLL with unit propagation and Papadimitriou random walk across Planted SAT, Critical Threshold (m=n), and Shuffled Hidden UNSAT Contradiction regimes.

## Key Verified V2 Highlights

- Shuffled Hidden UNSAT Contradiction (n=1200): Iterative Tarjan SCC (4.6617 ms [4.6542, 5.6522]) and Kosaraju SCC (4.4834 ms [4.4526, 4.4990]) prove UNSAT in <5 ms, while DPLL Unit-Prop already takes 15.7219 ms at n=150 (3.5x slower at 8x smaller n).
- Planted SAT (n=1200, m=1.8n): Tarjan SCC (5.0929 ms) and Kosaraju SCC (4.9437 ms) scale linearly; Papadimitriou random walk already hits 30.7097 ms at n=350.
- Critical Threshold (n=1200, m=1.0n): Kosaraju SCC (3.8753 ms) and Tarjan SCC (3.9936 ms) remain under 4 ms with tight IQR.

## V2 Benchmark Visualization

![V2 Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- **[PySAT (MiniSat / CaDiCaL bindings)](https://github.com/pysathq/pysat)**: Production CDCL SAT toolkit; does not directly benchmark linear-time 2-SAT implication-graph SCC solvers against DPLL and Papadimitriou walk.
- **[Z3 Theorem Prover](https://github.com/Z3Prover/z3)**: Heavyweight SMT solver without focused 2-SAT phase-transition and hidden-UNSAT adversarial scaling experiments.
- **[Aspvall-Plass-Tarjan (1979) 2-SAT Algorithm](https://en.wikipedia.org/wiki/2-satisfiability)**: Textbook linear-time algorithm rarely paired with reproducible empirical benchmarks showing exponential DPLL blowup on shuffled hidden UNSAT gadgets.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
