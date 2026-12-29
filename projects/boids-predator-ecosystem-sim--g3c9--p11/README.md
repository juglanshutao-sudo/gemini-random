# P11 · Spatial-Hash Boids & Predator-Prey Ecosystem Simulator

- **Batch**: `20261230-g3c9` | **Category**: `A` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview
Real-time Reynolds flocking and predator-prey ecosystem simulation using dynamic-span toroidal spatial hashing and energy-driven predator hunting.

## Core Mechanism
Dynamic cell-span spatial hash (`span = Math.ceil(radius / cellSize)`) ensuring zero missed neighbors at arbitrary perception radii, plus predator energy decay and capture mechanics.

## Key Results & Verification
All Node.js simulation tests pass, verifying 100% neighbor equivalence against brute-force at predator chase radius and energy conservation/capture.

## Quick Start & Tests
```bash
# Run tests
node tests/test_boids_engine.js
```
Entry point: `index.html`

## Verified References
- https://github.com/beneater/boids
- https://natureofcode.com/autonomous-agents/
- https://en.wikipedia.org/wiki/Flocking

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
