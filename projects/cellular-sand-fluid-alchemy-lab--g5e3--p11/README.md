# Cellular Falling-Sand & Fluid Alchemy Sandbox

- **Batch / Slot**: `20261230-g5e3` / `P11`
- **Category**: `A` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `index.html`
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive falling-sand cellular automaton simulating sand, water, stone, fire, wood, oil, and steam with density-driven liquid buoyancy, combustion, burnout lifetimes, and steam condensation.

## Core Mechanism

Two-pass cellular grid engine with material ID validation (0..6), fire burnout lifetime decay, lateral steam dispersion, and diagonal water/oil buoyancy swapping.

## Verified Results & Findings

Real-time brush painting, element reactions (fire+wood/oil, fire+water->steam), and density layering; core engine verified via Node.js automated tests (headless browser rendering blocked by sandbox Chromium zygote).

## V2 Adversarial Review Remediation

- Added material ID bounds validation (0..6) in paint/setCell operations.
- Added FIRE burnout lifetime, STEAM lateral dispersion, and diagonal WATER/OIL buoyancy swap.

## How to Run & Verify

```bash
node tests/test_sand_engine.js
```

## Verified References

- https://github.com/maxbittker/sandspiel
- https://github.com/The-Powder-Toy/The-Powder-Toy
- https://maxbittker.com/making-sandspiel/
