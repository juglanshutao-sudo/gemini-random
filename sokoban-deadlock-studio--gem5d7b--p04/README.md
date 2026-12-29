# Sokoban Solver & Deadlock Detector Studio (`sokoban-deadlock-studio--gem5d7b--p04`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P04` | **Category**: `B`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Interactive Sokoban studio with 4 BFS-verified solvable levels, static corner deadlock guard, undo stack, and move-optimal BFS hint solver.

## Independent Review & V3 Iteration
Reviewer A verified all 4 levels solvable (optimal moves: 3, 12, 22, 6), flagged Push-Optimal mislabeling, O(|q|) shift overhead, and unlocked post-solve moves; all fixed in V3.

## References
- [Culberson (1999) Sokoban is PSPACE-Complete](https://webdocs.cs.ualberta.ca/~joe/Preprints/Sokoban/)
- [Junghanns & Schaeffer (2001) Sokoban: Enhancing Single-Agent Search Using Domain Knowledge](https://www.sciencedirect.com/science/article/pii/S0004370201000834)
- [Sokoban Wiki: Deadlock Detection Algorithms](https://sokobano.de/wiki/index.php?title=How_to_detect_deadlocks)
