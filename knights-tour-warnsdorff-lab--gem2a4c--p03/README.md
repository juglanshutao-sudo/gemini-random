# Knight's Tour & Warnsdorff's Heuristic + Backtracking Lab

- **Project ID**: `knights-tour-warnsdorff-lab--gem2a4c--p03`
- **Batch**: `20261230-gem-2a4c` (`P03`, Category `B`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive 5x5 to 8x8 Knight's Tour puzzle and algorithmic lab featuring manual play with live Warnsdorff onward-degree hints, Undo, animated Warnsdorff+backtracking solver, and closed-tour detection.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer A flagged that clicking Solve discarded any manual partial path the user had already built.
- **V3**: Added solveWarnsdorffFromPartial(prefix) so Solve continues from the user's current partial tour first (falling back to path[0] only if unsolvable); passed node --check.

## Authoritative References
- [Conrad et al. (1994) On the Knight's Tour Problem, Discrete Applied Mathematics](https://www.sciencedirect.com/science/article/pii/0166218X94901384)
- [Warnsdorff's Rule — Wolfram MathWorld](https://mathworld.wolfram.com/KnightsTour.html)
- [Squirrel & Cull (1996) A Warnsdorff-Rule Algorithm for Knight's Tours on Square Boards](https://ir.library.oregonstate.edu/concern/technical_reports/44558g25m)
