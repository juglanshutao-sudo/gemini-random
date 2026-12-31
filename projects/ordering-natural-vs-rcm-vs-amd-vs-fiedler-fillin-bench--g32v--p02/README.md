# Sparse SPD Reordering & Cholesky Fill-In Benchmark (Natural vs RCM vs ExactMinDeg vs Fiedler)

- **Batch / Slot**: `20261231-g32v` / `P02`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled 8-seed benchmark evaluating Natural, Reverse Cuthill-McKee (RCM), Exact Minimum Degree (ExactMinDeg), and Spectral Fiedler orderings across 4 sparse graph families (Grid2D_Chords, Lattice3D_5x5x5, ScaleFree_BA120, Geom2D_N120) on symbolic Cholesky fill-in ratio, matrix bandwidth, factorization FLOPs, and ordering runtime.

## Core Mechanism
Exact symbolic Cholesky elimination graph verified against numerical Cholesky nonzeros, sign-canonicalized Fiedler vector ordering, Cholesky FLOPs accounting, and warmup-stabilized repeated-run median timing.

## V2 Verified Benchmark Highlights (`results/summary.json`)

| Graph Family | Natural Fill / FLOPs | RCM Fill / BW | ExactMinDeg Fill / FLOPs | Fiedler Fill / BW |
| --- | --- | --- | --- | --- |
| Grid2D_Chords | 7.08x / 98118 | 4.59x / 31 | 2.71x / 10502 | 4.17x / 42 |
| Lattice3D_5x5x5 | 7.50x / 122913 | 4.72x / 21 | 3.18x / 20117 | 5.38x / 30 |
| ScaleFree_BA120 | 8.23x / 113458 | 3.37x / 63 | 1.63x / 3400 | 5.16x / 64 |
| Geom2D_N120 | 4.70x / 156467 | 2.16x / 30 | 1.55x / 14379 | 1.89x / 48 |

![V2 Benchmark Chart](assets/benchmark.png)
## Reference Projects & Gap Analysis
- https://github.com/GPUPeople/ParallelBatchRCM
- https://github.com/spinflip/lattice_in_line/blob/main/pyproject.toml
- https://github.com/scipy/scipy/blob/main/scipy/sparse/csgraph/_reordering.pyx

**Gap Analysis**: SciPy exposes RCM alone while specialized repos focus on GPU batching or single spectral heuristics without comparing bandwidth vs Cholesky fill-in vs factorization FLOPs side-by-side. This study demonstrates why RCM minimizes bandwidth (21–31) whereas ExactMinDeg minimizes fill-in (1.55x–3.18x) and Cholesky FLOPs (up to 33x reduction on ScaleFree_BA120).

## V2 Remediation Highlights
Added n==0 empty-graph guard, sign-canonicalized Fiedler vector, added symbolic Cholesky FLOPs panel (Panel C), warmup + repeat median ordering timing, and log-scale Panel D with IQR error bars.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
