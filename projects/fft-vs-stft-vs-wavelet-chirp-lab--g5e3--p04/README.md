# Time-Frequency Resolution Lab: Windowed-FFT vs STFT(N=64/256) vs Morlet-CWT

- **Batch / Slot**: `20261230-g5e3` / `P04`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/run_benchmark.py`
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled time-frequency trade-off lab measuring chirp instantaneous-frequency RMSE, 15-trial off-grid transient burst localization error, and warmed median runtime across Windowed-FFT, STFT(N=64), STFT(N=256), and reflect-padded Morlet-CWT.

## Core Mechanism

Correct DC/Nyquist single-sided FFT scaling, exact STFT frame centers (starts+(nperseg-1)/2)/fs, reflect-padded Morlet CWT with Nyquist validation, shared [0.15, 1.85]s interior window, and dual y-axis Pareto panel.

## Verified Results & Findings

Over the shared [0.15, 1.85]s interior chirp window and 15 off-grid transient bursts (t0 ~ U(0.85, 1.15), sigma=0.35): STFT(N=256) achieves the lowest chirp RMSE (1.20 ± 0.02 Hz, 0.325 ms) but coarse burst timing (8.11 ± 7.58 ms); STFT(N=64) tightens burst error to 2.61 ± 1.54 ms (0.113 ms) at 4.63 ± 0.02 Hz chirp RMSE; Morlet-CWT wins joint time-frequency localization (1.84 ± 0.11 Hz chirp RMSE, 1.24 ± 0.88 ms burst error) at a 50x–140x runtime cost (16.043 ms); Windowed-FFT runs in 0.049 ms but cannot track non-stationary frequency (63.22 ± 1.37 Hz, burst N/A).

## V2 Adversarial Review Remediation

- Fixed single-sided FFT DC/Nyquist 2x scaling bug and STFT frame center alignment to (starts+(nperseg-1)/2)/fs.
- Added reflect-padding and Nyquist frequency validation to Morlet-CWT and evaluated all methods on a shared [0.15, 1.85]s interior window.
- Replaced single on-grid burst with 15 off-grid Monte Carlo bursts, added warmed 25-repeat median compute_ms, and converted Panel 3 to dual y-axes (Hz vs ms).

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.ShortTimeFFT.html
- https://pywavelets.readthedocs.io/en/latest/ref/cwt.html
- https://psl.noaa.gov/people/gilbert.p.compo/Torrence_compo1998.pdf
- https://github.com/overlordgolddragon/ssqueezepy
