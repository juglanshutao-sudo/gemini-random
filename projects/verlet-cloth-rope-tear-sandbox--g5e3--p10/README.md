# Interactive Verlet Cloth & Rope Tearing Physics Sandbox

- **Batch / Slot**: `20261230-g5e3` / `P10`
- **Category**: `A` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `index.html`
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive HTML5 Canvas Verlet integration cloth and rope tearing simulator with Jakobsen constraint relaxation, adjustable wind/gravity/tear thresholds, shear links, and decoupled Node-tested physics engine.

## Core Mechanism

Position-based Verlet integration with validated tearThreshold > 1, dt/iterations/damping guards, coincident-node guard (dist < 1e-6), rows >= 1 rope mode, and optional diagonal shear constraints.

## Verified Results & Findings

Supports interactive dragging, knife tearing, pin toggling, wind gusts, and rope/cloth presets; headless browser screenshot blocked by sandbox Chromium zygote seccomp policy, core physics fully unit-tested in Node.js.

## V2 Adversarial Review Remediation

- Added strict parameter validation for tearThreshold > 1, dt, iterations, and damping.
- Added coincident-node division-by-zero guard (dist < 1e-6), rows >= 1 rope mode, and optional diagonal shear links.

## How to Run & Verify

```bash
node tests/test_cloth_engine.js
```

## Verified References

- https://achrafkassioui.com/library/Thomas-Jakobsen-Advanced-Character-Physics-2001.pdf
- https://github.com/subprotocol/verlet-js
- https://github.com/dissimulate/Tearable-Cloth
