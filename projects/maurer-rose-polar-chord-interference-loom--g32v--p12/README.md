# Maurer Rose Polar Chord Interference Art Loom

- **Batch / Slot**: `20261231-g32v` / `P12`
- **Category**: `B` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `web/index.html`

## Overview
Interactive HTML5 Canvas generative geometry studio for Maurer roses r = sin(n * k * d) with live (n, d) parameter animation, rainbow/aurora/monochrome chord shaders, geometric invariant telemetry, and one-click SVG export.

## Core Mechanism
Exact polar-chord generator computing petal count (handling negative n via abs(n)), cyclic period 360/gcd(360, d), degenerate d%360==0 detection, total chord length, and deterministic SVG vector export.

## Reference Projects & Gap Analysis
- https://github.com/Ashikpaul/Maurer-Rose
- https://github.com/jarvisar/geometric
- https://github.com/jasonwebb/morphogenesis-resources/blob/main/README.md

**Gap Analysis**: Typical Maurer rose demos render static p5.js sketches without analytical cycle/chord invariants or vector export. This loom adds live geometric diagnostics, degenerate-angle guards, and instant downloadable SVG output.

## V2 Remediation Highlights
Fixed negative-n petal count using abs(n), added explicit is_degenerate flag when d%360==0, and added interactive SVG download button in web UI.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
