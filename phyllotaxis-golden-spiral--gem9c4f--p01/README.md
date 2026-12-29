# P01 — Phyllotaxis Golden-Angle Spiral & Fibonacci Lattice Lab

- **Project ID**: `phyllotaxis-golden-spiral--gem9c4f--p01`
- **Batch**: `20261230-gem-9c4f` | **Category**: `A` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive Vogel phyllotaxis model (r = c*sqrt(n), theta = n*alpha) with Fibonacci parastichy arm coloring (mod 21 / mod 34), animated divergence-angle sweep, and exact full-array nearest-neighbor packing uniformity telemetry.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer A flagged truncated [i-89, i+90] nearest-neighbor window distorting rational-angle spoke statistics and 0.005-deg slider snapping 137.508 to 137.510.
- **V3 (Fixes & Regression)**: Upgraded minNeighborStats to full-array nearest-neighbor scan and refined slider step to 0.001 deg; verified with node --check.

## Authoritative References
- [Vogel (1979) A Better Way to Construct the Sunflower Head, Mathematical Biosciences](https://doi.org/10.1016/0025-5564(79)90080-4)
- [Prusinkiewicz & Lindenmayer — The Algorithmic Beauty of Plants (Ch. 4)](http://algorithmicbotany.org/papers/#abop)
- [Ridley (1982) Packing Efficiency in Sunflower Heads, Mathematical Biosciences](https://doi.org/10.1016/0025-5564(82)90056-6)
