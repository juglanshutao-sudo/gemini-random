# P12 · Euclidean Polyrhythm & Bjorklund Sequencer

- **Batch**: `20261230-g3c9` | **Category**: `B` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview
Interactive WebAudio circular polyrhythm sequencer powered by Toussaint's Bjorklund algorithm with rotation, multi-track LCM cycle calculation, and classic world-rhythm presets.

## Core Mechanism
Exact Bjorklund pulse distributor (`src/bjorklund.js`) with iterative integer GCD/LCM polyrhythm cycle computation and Canvas radial beat visualizer.

## Key Results & Verification
Verified classic rhythms (`E(3,8)` Tresillo, `E(5,8)` Cinquillo, `E(5,16)` Bossa Nova) and edge-case numeric safety in Node.js.

## Quick Start & Tests
```bash
# Run tests
node tests/test_bjorklund.js
```
Entry point: `index.html`

## Verified References
- https://cgm.cs.mcgill.ca/~godfried/publications/banff-extended.pdf
- https://github.com/tonejs/tone.js/
- https://github.com/tidalcycles/strudel

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
