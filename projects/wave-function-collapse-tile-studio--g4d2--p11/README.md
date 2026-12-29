# Wave Function Collapse (WFC) Adjacency Tile Studio

- **Batch / Slot**: `20261230-g4d2` / `P11`
- **Category**: `A` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `index.html`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive 2D Wave Function Collapse procedural map generator with Shannon-entropy cell selection, arc-consistency propagation, seeded reproducibility, and contradiction recovery.

## Core Mechanism

Deterministic PRNG, positive-weight Shannon entropy calculation, AC-3-style constraint propagation, and full post-collapse consistency verification.

## V2 Adversarial Review Fixes

- Validated positive integer `width` and `height` inputs before allocating domains.
- Skipped tiles with `weight <= 0` in both initial domains and `shannonEntropy`.
- Verified full grid collapse before returning `success: true` and hardened `verifyConsistency`.

## How to Run & Verify

```bash
node --test tests/test_wfc_engine.js
```

## Verified References

- https://github.com/mxgmn/WaveFunctionCollapse
- https://github.com/BorisTheBrave/DeBroglie
- https://www.youtube.com/watch?v=0bcZb-SsnrA
