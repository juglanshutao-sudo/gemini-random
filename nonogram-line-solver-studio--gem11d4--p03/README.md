# Nonogram (Picross) Line-Deduction & Backtracking Solver Studio

- **Project ID**: `nonogram-line-solver-studio--gem11d4--p03`
- **Batch**: `20261230-gem-11d4` (`P03`, Category `B`)
- **Entrypoint**: `index.html`
- **Independent Reviews**: 1

## Overview
Interactive Nonogram puzzle player and exact solver combining line-intersection constraint propagation with backtracking search to guarantee unique completion on both line-solvable and branching puzzles.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable index.html prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: CRITICAL V2 fix: added exact backtracking search() fallback after line-propagation fixpoint; Node.js verification confirms both heart (5x5) and rocket (7x7, previously 8 unknowns) solve uniquely with 0 unknowns.

## Authoritative References
- [Batenburg & Kosters (2009) Solving Nonograms by Combining Relaxations](https://doi.org/10.1016/j.patcog.2008.12.003)
- [Ueda & Nagao (1996) NP-Completeness Results for NONOGRAM](https://en.wikipedia.org/wiki/Nonogram)
- [Wolter — Survey of Nonogram Solving Algorithms (WebPBN)](https://webpbn.com/survey/)
