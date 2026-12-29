# Sliding 15-Puzzle & IDA* Optimal Hint Lab (`P04`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `B`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive 3x3 (8-Puzzle) and 4x4 (15-Puzzle) sliding puzzle with parity solvability verification and an IDA* optimal first-move solver using strictly admissible Manhattan + row/column Linear Conflict heuristics.

## V2 → V3 Independent Review & Hardening
Reviewer A caught CRITICAL idaStarFirstMove bug conflating returned f-bound with tile index (producing fake hints) and MAJOR inadmissible pair-counting linear conflict heuristic; V3 fixed both with discriminated result objects and greedy max-conflict tile removal across rows & columns.

## References
- [Korf (1985) Depth-First Iterative-Deepening: An Optimal Admissible Tree Search (IDA*)](https://www.sciencedirect.com/science/article/pii/0004370285900840)
- [Hansson, Mayer & Yung (1992) Criticizing Solutions to Relaxed Models Yields Powerful Admissible Heuristics (Linear Conflict)](https://www.sciencedirect.com/science/article/pii/0020025592900254)
- [Wolfram MathWorld — 15 Puzzle Solvability Parity](https://mathworld.wolfram.com/15Puzzle.html)
