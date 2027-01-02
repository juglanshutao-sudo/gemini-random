# Linear Assignment Problem Benchmark (Greedy vs Auction vs Vectorized Hungarian vs LAPJV)

- **Batch / Slot**: `20261231-g32v` / `P04`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled 8-seed benchmark comparing Greedy, Bertsekas epsilon-scaling Auction, NumPy-vectorized Hungarian (Kuhn-Munkres), and Jonker-Volgenant (LAPJV) across Uniform, Euclidean2D, and NearTied cost regimes (N=16..128).

## Core Mechanism
Apples-to-apples NumPy-vectorized Hungarian vs LAPJV shortest-augmenting-path solver, scale-invariant Auction eps_min, optimality gap verification against exact optimum, and log-log scaling curves.

## V2 Verified Benchmark Highlights (`results/summary.json`)

| Regime (N=64) | Greedy Gap / ms | Auction Gap / ms | Hungarian Gap / ms | LAPJV Gap / ms |
| --- | --- | --- | --- | --- |
| Uniform_N64 | 106.14% / 0.51ms | 0.00% / 3.98ms | 0.00% / 4.23ms | 0.00% / 0.98ms |
| Euclidean2D_N64 | 21.54% / 0.58ms | 0.00% / 4.53ms | 0.00% / 5.84ms | 0.00% / 2.22ms |
| NearTied_N64 | 0.49% / 0.44ms | 0.00% / 7.52ms | 0.00% / 12.52ms | 0.00% / 2.15ms |

![V2 Benchmark Chart](assets/benchmark.png)
## Reference Projects & Gap Analysis
- https://github.com/berhane/LAP-solvers
- https://github.com/cheind/py-lapsolver
- https://github.com/gatagat/lap
- https://github.com/raphaelreme/pylapy

**Gap Analysis**: Existing wrappers benchmark C++ LAPJV against pure-Python loops without equalizing vectorization or measuring Greedy's regime-dependent optimality collapse. Equalizing Hungarian with NumPy vectorization shows LAPJV still maintains a 4.3x–5.0x algorithmic speedup (3.16ms vs 14.08ms at N=128) while Greedy suffers a 106.1% median cost gap on Uniform_N64.

## V2 Remediation Highlights
NumPy-vectorized Hungarian for fair apples-to-apples comparison against LAPJV, scale-invariant Auction eps_min, n==1 and negative/fractional/constant matrix guards, symlog Panel A, explicit clean x-ticks without minor-tick overlap on Panel C, and raised Panel D headroom.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
