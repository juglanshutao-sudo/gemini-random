# N-Queens Backtracking vs Min-Conflicts Local Search CSP Lab

- **Project ID**: `nqueens-minconflicts-lab--gem2a4c--p04`
- **Batch**: `20261230-gem-2a4c` (`P04`, Category `B`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive N-Queens Constraint Satisfaction Problem lab (N=4..24) contrasting Chronological Backtracking DFS against O(N) Min-Conflicts local search with live conflict-pair highlighting and step telemetry.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer A flagged that Min-Conflicts restarts wiped cumulative steps via randomize(false) and Backtracking cap left stale steps in the UI.
- **V3**: Tracked cumulative totalSteps across up to 10 Min-Conflicts restarts with explicit cap status and updated steps on Backtracking node cap; passed node --check.

## Authoritative References
- [Minton, Johnston, Philips & Laird (1992) Minimizing Conflicts: A Heuristic Repair Method for Constraint Satisfaction and Scheduling Problems, Artificial Intelligence](https://www.sciencedirect.com/science/article/pii/000437029290007K)
- [Russell & Norvig — Artificial Intelligence: A Modern Approach (Ch. 6 CSPs)](https://aima.cs.berkeley.edu/)
- [Sosic & Gu (1990) A Polynomial Time Algorithm for the N-Queens Problem, SIGART Bulletin](https://dl.acm.org/doi/10.1145/101340.101343)
