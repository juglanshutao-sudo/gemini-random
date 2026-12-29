# Lights Out Matrix Lab (GF(2) Optimal Null-Space Solver) (`P04`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `B`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive 3x3/4x4/5x5 Lights Out puzzle paired with an exact GF(2) Gauss-Jordan RREF solver that enumerates the 2^nullity null-space coset to guarantee minimum-click optimal hints.

## V2 → V3 Independent Review & Hardening
Reviewer A verified 200/200 solvable random boards per grid size and noted that 4x4/5x5 singular boards have non-trivial null spaces; upgraded solveGF2 to solveGF2Optimal in V3 with exact 2^nullity coset search for minimum Hamming-weight hints.

## References
- [Anderson & Feil (1998) Turning Lights Out with Linear Algebra](https://www.jstor.org/stable/2690705)
- [Jaap's Puzzle Page — Lights Out Mathematics](https://www.jaapsch.net/puzzles/lights.htm)
- [Wolfram MathWorld — Lights Out Puzzle](https://mathworld.wolfram.com/LightsOutPuzzle.html)
