# Spectral PSD Estimators Benchmark (Periodogram vs Bartlett vs Welch Hann 50% vs Sine Multitaper)

- **Batch / Slot**: `20261231-g30t` / `P03`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled 15-seed spectral density benchmark (n=1024, fs=1024 Hz) comparing Periodogram, Bartlett (M=8), Welch (Hann 50%), and Sine Multitaper (K=7) across AR(2) broadband, AR(4) steep colored spectrum, high-dynamic-range weak-tone leakage, and close two-tone resolution.

## Core Mechanism

Zero-padded 2048-point FFTs, periodic Hann window normalization, orthogonal Riedel-Sidorenko sine tapers, odd-nfft Nyquist scaling fix, Log-Spectral Distance (LSD dB), weak-tone prominence, and two-tone valley depth.

## Reference Projects & Gap Analysis

- https://github.com/gaprieto/multitaper
- https://github.com/nipy/nitime/blob/master/doc/examples/multi_taper_spectral_estimation.py
- https://github.com/scipy/scipy/issues/14740

**Gap Analysis**: Existing multitaper repos showcase single-dataset plots without matched-EDOF comparisons against Bartlett and Welch on steep AR(4) leakage and close-tone valley depth. This benchmark quantifies the exact bias-variance-leakage-resolution trade-off across 4 regimes.

## Benchmark Visualization

![Benchmark Results](assets/benchmark.png)

## Key Verified Results

- **AR(2) Resonant Broadband**: Bartlett (**1.62 dB**), Multitaper (**1.75 dB**), and Welch (**1.77 dB**) all cut Periodogram's **6.11 dB** LSD by >70%.
- **AR(4) Steep Colored Spectrum**: Bartlett's rectangular window suffers catastrophic sidelobe leakage (**7.22 dB**, worse than Periodogram's 5.93 dB), whereas Multitaper (**1.75 dB**) and Welch (**1.77 dB**) stay rock-solid.
- **High Dynamic Range (150.37 Hz + 195 Hz at −34.9 dB)**: Welch achieves **27.17 dB** weak-tone prominence and Multitaper **21.53 dB**, vs Periodogram (10.43 dB) and Bartlett (4.46 dB).
- **Close Two-Tone Resolution (120 & 132 Hz)**: Periodogram resolves the deepest valley (**42.41 dB**) at high variance cost; among variance-reduced methods, Multitaper (**17.66 dB**) beats Welch (**12.52 dB**) and Bartlett (**7.50 dB**).

## V0–V3 Iteration Summary

- **V0**: Registered slot `P03` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)) followed by targeted fixes: Fixed odd-nfft Nyquist halving bug, periodic Hann window (sym=False), short-signal guard in psd_welch, matched nfft=2048 full-range curves for Bartlett in Panels B/C, added 120/132 Hz dotted markers, and extended Panel D taper/segment sweep cleanly to K/M=15.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
