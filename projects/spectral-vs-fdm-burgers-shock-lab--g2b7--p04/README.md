# 1D Periodic Burgers' Equation Shock-Capturing vs Pseudo-Spectral Benchmark

- **Batch / Slot**: `20261230-g2b7` / `P04`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: dedalusProject/dedalus, clawpack/pyclaw, spectralDNS/shenfun

## V2–V3 Review Fixes
Fixed exact MUSCL slope-limiter division-by-zero on negative plateaus, replaced hermgauss with overflow-free log-space uniform Cole-Hopf quadrature, updated docstring.
