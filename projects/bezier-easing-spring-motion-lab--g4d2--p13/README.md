# Cubic-Bezier Easing & Damped Harmonic Spring Motion Lab

- **Batch / Slot**: `20261230-g4d2` / `P13`
- **Category**: `D` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `index.html`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive UI motion-curve workbench comparing Newton-Raphson cubic-Bezier easing curves against RK4 damped harmonic springs with live phase-space plots and CSS/JSON export.

## Core Mechanism

Monotonic cubic-Bezier solver, RK4 spring-damper integrator with finite parameter validation, settling-time/overshoot telemetry, and interactive preview track.

## V2 Adversarial Review Fixes

- Validated finite `stiffness > 0`, `mass > 0`, `damping >= 0`, `dt > 0`, and `maxTime >= 0` throwing `RangeError` on invalid parameters.
- Added a hard maximum-step cap in spring integration to prevent infinite loops or memory exhaustion on tiny `dt`.

## How to Run & Verify

```bash
node --test tests/test_motion_curves.js
```

## Verified References

- https://github.com/gre/bezier-easing
- https://github.com/pmndrs/react-spring
- https://github.com/motiondivision/motion
