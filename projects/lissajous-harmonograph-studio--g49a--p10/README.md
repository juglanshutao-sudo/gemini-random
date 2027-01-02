# Lissajous & Damped 4-Pendulum Harmonograph Studio

- **Batch / Slot**: `20270101-g49a` / `P10`
- **Category**: `A` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Interactive HiDPI Canvas harmonograph and Lissajous curve studio paired with a pure-Python physics engine supporting damped 4-pendulum synthesis, rational frequency-ratio presets, curvature/arclength telemetry, and SVG/PNG export.

## Reference Projects & Gap Analysis
- [Desmos Graphing Calculator](https://www.desmos.com/calculator) — **Gap**: General equation plotter without dedicated 4-pendulum damped harmonograph presets, progressive ink rendering, or local Python SVG exporter.
- [Harmonograph.js / Processing Sketches](https://processing.org/) — **Gap**: Single-file demos lacking paired deterministic Python geometry verification, curvature metrics, and HiDPI interactive parameter controls.
- [Matplotlib Parametric Plots](https://matplotlib.org/) — **Gap**: Static offline plotting library rather than a real-time interactive HiDPI Canvas studio with progressive stroke playback.

## V2 Verified Highlights & Remediation
- 4-pendulum damped harmonograph engine (`x(t) = A1*e^(-d1*t)*sin(f1*t+p1) + A2*e^(-d2*t)*sin(f2*t+p2)`) with Lissajous special-case presets and SVG export.
- R5 V2 hardening: strict input validation rejecting `bool` as numeric parameters, non-finite `NaN`/`Inf` values, negative damping, and non-positive step counts.
- HiDPI Canvas UI (`web/index.html`, `web/app.js`) verified with `node --check`.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
