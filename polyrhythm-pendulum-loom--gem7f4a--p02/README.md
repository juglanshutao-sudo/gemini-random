# Polyrhythm Pendulum Loom (`P02`)

- **Project ID**: `polyrhythm-pendulum-loom--gem7f4a--p02`
- **Batch**: `20261230-gem-7f4a` | **Category**: `A` (视觉与交互作品) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Coupled RK4 pendulum phase-space loom & Web Audio FM polyrhythm synthesizer with 4 presets, phase-portrait trails, and peak-normalized 4s offline WAV + PNG export.

## References (>= 3)
- **Pendulum Waves (Harvard Natural Sciences)** (https://sciencedemonstrations.fas.harvard.edu/presentations/pendulum-waves): Added coupled torsion & real-time Web Audio FM synthesis
- **Tone.js / Web Audio FM Synth Examples** (https://tonejs.github.io/examples/): Zero-dependency vanilla Web Audio + offline WAV export
- **Processing Generative Pendulum Trails** (https://openprocessing.org/): Combined live pendulum view with simultaneous theta-omega phase loom

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed WAV export clipping via peak normalization, audited RK4 vs Euler offline integration & Web Audio safety.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
