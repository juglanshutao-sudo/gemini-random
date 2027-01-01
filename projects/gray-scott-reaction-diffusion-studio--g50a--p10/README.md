# Gray-Scott Reaction-Diffusion Interactive PDE Studio

- **Batch**: `20270101-g50a` | **Slot**: `P10` | **Category**: `A` | **Track**: `standard` | **Stage**: `V3`

## Overview

Interactive HiDPI Canvas & Python PDE studio simulating Gray-Scott reaction-diffusion morphogenesis (coral, mitosis, labyrinth, solitons) with CFL stability guards and real-time brush seeding.

## Reference Projects & Gap Analysis

- [Karl Sims Reaction-Diffusion Tutorial](https://www.karlsims.com/rd.html): Classic reference; our studio pairs a verified Python PDE solver with CFL validation and an interactive HiDPI browser canvas.
- [pmneila/jsexp Gray-Scott](https://pmneila.github.io/jsexp/grayscott/): WebGL demo; our project adds deterministic headless Python unit tests and preset feed/kill exploration.
- [Ready (GollyGang)](https://github.com/GollyGang/ready): Desktop C++/OpenCL simulator; our zero-dependency web+Python studio runs anywhere without compilation.

## Key Verification & Empirical Findings (V2 -> V3)

Verified deterministic PDE evolution, periodic 9-point Laplacian conservation, CFL stability check (`dt * max(du, dv) <= 0.25`), and JS syntax (`node --check`). Browser screenshot capture is blocked by sandbox Chromium zygote restrictions (honestly recorded).

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Flagged missing CFL stability check and `seed_square` bounds validation (P1). Added explicit CFL stability assertion and bounds checks in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && node --check web/app.js
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
- Browser rendering note: `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`; Python engine verified via `unittest`).
