# Wilson's Loop-Erased Random Walk (UST) vs Recursive Backtracker Maze Studio

- **Project ID**: `maze-wilson-aldous-studio--gem2a4c--p09`
- **Batch**: `20261230-gem-2a4c` (`P09`, Category `D`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive maze generation & structural topology studio comparing Wilson's Uniform Spanning Tree (loop-erased random walk) against Recursive Backtracker (DFS) with dead-end ratio, 3-way junction count, and BFS shortest-path telemetry.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer C flagged minor (seed, N) PRNG seed collision in seed*31+N and missing unreachable guard in solveBFS.
- **V3**: Replaced seed hash with Knuth multiplicative XOR hash and guarded BFS path reconstruction; passed node --check.

## Authoritative References
- [Wilson (1996) Generating Random Spanning Trees More Quickly than the Cover Time, STOC](https://dl.acm.org/doi/10.1145/237814.237880)
- [Jamis Buck — Mazes for Programmers](https://pragprog.com/titles/jbmaze/mazes-for-programmers/)
- [Mike Bostock — Visualizing Algorithms (Wilson's Algorithm)](https://bost.ocks.org/mike/algorithms/)
