# A* / Jump Point Search (JPS) / Dijkstra Pathfinding Arena

- **Batch / Slot**: `20261230-g4d2` / `P10`
- **Category**: `A` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `index.html`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive 2D grid pathfinding arena comparing Dijkstra, A* (Octile/Manhattan), and Jump Point Search (JPS) with obstacle painting, corner-cutting control, and live expansion metrics.

## Core Mechanism

Binary min-heap priority queue, symmetric JPS jump pruning with strict diagonal corner-cutting guards, and Canvas step-by-step frontier visualization.

## V2 Adversarial Review Fixes

- Guarded empty grids, out-of-bounds coordinates, and unwalkable `start`/`goal` cells cleanly.
- Enforced `allowCornerCut=false` diagonal corner-blocking checks consistently across A*, Dijkstra, and JPS.

## How to Run & Verify

```bash
node --test tests/test_pathfinder.js
```

## Verified References

- https://github.com/qiao/PathFinding.js/
- https://ojs.aaai.org/index.php/AAAI/article/view/7994
- https://www.redblobgames.com/pathfinding/a-star/introduction.html
