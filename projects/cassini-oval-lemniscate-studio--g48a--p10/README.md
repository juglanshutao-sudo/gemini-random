# Cassini Oval & Lemniscate of Bernoulli Studio

- **Batch / Slot**: `20270101-g48a` / `P10`
- **Category**: `A` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HiDPI HTML5 Canvas & Python analytical studio for Cassini ovals (r^4 - 2a^2 r^2 cos(2theta) + a^4 = b^4), exploring the topology transition from twin ovals (b<a) through the Lemniscate of Bernoulli (b=a) to pinched peanut and convex oval regimes.

## Key Verified V2 Highlights

- HiDPI HTML5 Canvas studio with real-time a/b sliders, regime indicator (two ovals, Bernoulli lemniscate, pinched, convex), and focus markers.
- R5 V2 hardening: scale-normalized polar discriminant preventing float OverflowError on extreme parameters like a=1e200, b=1e200.

## Reference Projects & Gap Analysis

- **[Desmos Graphing Calculator](https://www.desmos.com/calculator)**: General implicit plotter without dedicated b/a regime classification, analytical focus/area telemetry, and standalone offline Python verification.
- **[GeoGebra Classic](https://www.geogebra.org/)**: Heavy interactive geometry suite rather than a zero-dependency single-page HiDPI Canvas Cassini topology explorer.
- **[Wolfram Demonstrations (Cassini Ovals)](https://demonstrations.wolfram.com/)**: Requires Wolfram Player/CDF rather than pure browser HTML5 Canvas + pure-Python analytical unit tests.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
