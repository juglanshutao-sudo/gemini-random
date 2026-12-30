# RLC Circuit Bode, Nyquist, Phasor & Step-Response Interactive Sandbox

- **Batch / Slot**: `20261231-g30t` / `P10`
- **Category**: `B` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `web/index.html`

## Overview

Interactive RLC circuit analysis sandbox and Python physics core computing exact complex transfer functions H(jω), log-spaced Bode magnitude/phase plots, Nyquist contours, animated phasor diagrams, and underdamped/critically-damped/overdamped step responses.

## Core Mechanism

Analytic transfer functions for series/parallel RLC (lowpass, bandpass, highpass, notch), numerically guarded damping regimes around ζ=1, adaptive overdamped time-horizon scaling via slow-pole time constant τ_slow, and synced Canvas web UI.

## Reference Projects & Gap Analysis

- https://github.com/FKELADA/Omega-Lab
- https://github.com/ikjbi/nervus
- https://github.com/yangshuai2022-star/llc_design_tool_v1

**Gap Analysis**: Most lightweight RLC web tools plot only Bode magnitude or suffer numerical instability near critical damping (ζ≈1) and truncate slow overdamped transients. This studio couples an audited Python core with live Bode, Nyquist, Phasor, and Step canvases.

## Key Verified Results

- Analytic Bode/Nyquist/Step engine verified across underdamped, critically damped (`ζ=0.999999`), and heavily overdamped (`ζ=10`) circuits.
- **3/3 Python unit tests passing** + `node --check web/app.js` PASS.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P10` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Fixed `math domain error` at `zeta=0.999999` by clamping `sqrt(max(0.0, ...))` with a `|zeta - 1| < 1e-4` critical-damping branch, and scaled overdamped `t_end` dynamically to `6 / s_slow` so heavy overdamping settles cleanly.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
