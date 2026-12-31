# Hindmarsh-Rose 3D Bursting Neuron & Chaos Phase-Space Sandbox

- **Batch / Slot**: `20261231-g33w` / `P10`
- **Category**: `B` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HTML5 Canvas 3D phase-space & membrane-potential sandbox plus Python RK4 engine with hysteresis spike/ISI metrics for Hindmarsh-Rose neuronal bursting and chaos.

## Verified Results & Verification Notes

Python `unittest` verified bursting spike extraction (`>= 5` spikes) and divergence/hysteresis error guards; `web/app.js` passed `node --check`.

## Interactive Browser Experience

Open `web/index.html` directly in a browser (zero external build steps).

## Reference Projects & Gap Analysis

- [OpenSourceBrain/HindmarshRose1984](https://github.com/OpenSourceBrain/HindmarshRose1984) — NeuroML2 cell definition without zero-dependency browser 3D phase-space sandbox or live ISI telemetry.
- [sgalella/BiologicalNeuralModels](https://github.com/sgalella/BiologicalNeuralModels) — Static Python scripts lacking interactive real-time external current/adaptation sliders and fixed-timestep Canvas rendering.
- [Frederic-vW/hindmarsh-rose-2d](https://github.com/Frederic-vW/hindmarsh-rose-2d) — 2D lattice simulation requiring offline Matplotlib/VideoIO rendering rather than instant single-neuron interactive exploration.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Added `math.isfinite` / `OverflowError` divergence guards and `dt > 0` & `thresh_hi > thresh_lo` validation in `src/hr_engine.py`.
- Upgraded `web/app.js` to a display-Hz-independent fixed-timestep accumulator (`dt=0.02`), `Number.isFinite` divergence auto-pause banner, and live Spike Count / Mean ISI HUD.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
