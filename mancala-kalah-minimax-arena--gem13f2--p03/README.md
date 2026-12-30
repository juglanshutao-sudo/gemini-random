# Mancala (Kalah) Alpha-Beta Minimax & Extra-Turn Strategy Arena

- **Project ID**: `mancala-kalah-minimax-arena--gem13f2--p03`
- **Batch**: `20261230-gem-13f2` (`P03`)
- **Category**: `B` — 博弈与解谜实验室
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Interactive Kalah(6,4) board game featuring exact sowing, free-turn chaining, opposite-pit capture, sweep endgame, and depth-configurable alpha-beta minimax AI with live move evaluation telemetry.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Tracked and canceled pending aiTimer handles on reset/new-move to prevent stale AI moves, and unified terminal evaluation scaling (evaluateTerminal = 10x store diff) across both base and child branches.

## References

- [Irving, G., Donkers, J. & Uiterwijk, J. (2000) Solving Kalah — ICGA Journal](https://doi.org/10.3233/ICG-2000-23303)
- [Knuth, D. E. & Moore, R. W. (1975) An Analysis of Alpha-Beta Pruning — Artificial Intelligence](https://doi.org/10.1016/0004-3702(75)90019-3)
- [Russell, S. & Norvig, P. (2020) Artificial Intelligence: A Modern Approach — Adversarial Search](https://aima.cs.berkeley.edu/)
