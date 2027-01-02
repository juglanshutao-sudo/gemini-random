# Rank Aggregation Benchmark: Borda vs Copeland vs Schulze vs Exact Kemeny-Young DP

**Batch**: `20261231-g26f` | **Slot**: `P02` | **Domain**: `E` | **Category**: `exploration` | **Status**: `V3`

## Overview
Quantitative social-choice benchmark comparing Borda count, Copeland, Schulze beatpath, and exact Held-Karp Kemeny-Young DP across Mallows profiles, impartial culture cycles, and Condorcet traps.

## Quick Start & Verification
```bash
python3 -m src.benchmark
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)

- Moved pairwise_matrix() inside the runtime scaling timer so all 4 methods are timed fairly end-to-end from raw voter rankings.
- Added Impartial Culture (phi=1.0) cyclic regime and randomized ground-truth permutations to eliminate ascending-index tie-break bias; methods now cleanly separate (Kemeny 0.0% < Schulze 0.26% < Copeland 0.52% < Borda 0.57%).
- Fixed phi=0.0 strict inequality in RIM Mallows sampler and added IQR error bars + zero-bar annotations to both chart panels.

## Verified References
- [Wikipedia — Kemeny method](https://en.wikipedia.org/wiki/Kemeny_method)
- [Schulze (2011) — A New Monotonic, Clone-Independent, Reversal Symmetric, and Condorcet-Consistent Election Method](https://ideas.repec.org/a/spr/sochwe/v36y2011i2p267-303.html)
- [Wikipedia — Borda count](https://en.wikipedia.org/wiki/Borda_count)
- [Dominik Peters — Kemeny Slides (referencing Kemeny 1959)](https://dominik-peters.de/slides/sqKemeny-slides.pdf)
