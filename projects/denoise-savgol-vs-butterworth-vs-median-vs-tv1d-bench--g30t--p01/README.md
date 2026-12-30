# 1D Signal Denoising Benchmark (Savitzky-Golay vs Zero-Phase Butterworth vs Rolling Median vs Condat TV-1D)

- **Batch / Slot**: `20261231-g30t` / `P01`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled multi-seed benchmark comparing Savitzky-Golay, zero-phase Butterworth IIR, Rolling Median, and exact O(n) Condat TV-1D across 4 signal/noise regimes (smooth chirp, piecewise step, 8% impulsive spikes, mixed ECG-like).

## Core Mechanism

Exact O(n) Condat taut-string TV-1D solver (KKT verified to 3.2e-14), expanded 10-point hyperparameter grid selection, SNR gain / RMSE / edge-correlation metrics across 12 seeds, and noise-std sweep.

## Reference Projects & Gap Analysis

- https://github.com/scipy/scipy/issues/5767
- https://github.com/SebDooley/equation_discovery_liquid_film_flows
- https://github.com/hasanmehediii/Thesis-Project

**Gap Analysis**: Prior repositories either compare only one linear filter family against TV-1D without impulsive-spike regimes or omit exact KKT-verified Condat TV-1D tuning. This benchmark unifies linear, order-statistic, and total-variation denoisers under a matched 10-point grid and explicit regime-level win/loss boundaries.

## Benchmark Visualization

![Benchmark Results](assets/benchmark.png)

## Key Verified Results

- **Smooth Chirp (Gaussian, σ=0.30)**: Butterworth leads at **+11.19 dB** SNR gain (RMSE 0.084), followed by Savitzky-Golay (**+10.49 dB**, RMSE 0.091), Rolling Median (+7.07 dB), and TV-1D (+6.22 dB).
- **Piecewise Step (Gaussian, σ=0.30)**: Condat TV-1D dominates at **+13.45 dB** (RMSE 0.065) with zero Gibbs ringing, beating Rolling Median (+7.64 dB), Butterworth (+4.42 dB), and Savitzky-Golay (+4.08 dB).
- **Smooth Chirp + 8% Impulsive Spikes**: Rolling Median crushes L2-based denoisers at **+21.05 dB** (RMSE 0.119) vs Savitzky-Golay (+11.79 dB), Butterworth (+11.45 dB), and TV-1D (+9.89 dB).
- **Mixed ECG-Like (Gaussian, σ=0.25)**: Condat TV-1D edges out Butterworth (**+9.56 dB** vs **+8.26 dB**) by preserving sharp QRS spikes without ringing.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P01` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)) followed by targeted fixes: Expanded tuning grids to 10 points (eliminating upper-bound clipping on TV-1D lambda and SG/Median windows), added short-signal and NaN/Inf input guards, resolved Panel C legend overlap, annotated spike clipping (±3.5–6.0), and added ±1 SD bands on Panel D.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
