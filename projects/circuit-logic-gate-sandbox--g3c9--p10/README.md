# P10 · Interactive Digital Logic Gate & Latch Sandbox

- **Batch**: `20261230-g3c9` | **Category**: `A` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview
Browser-based 3-value (`0`/`1`/`X`) digital circuit simulator with combinational gates, D-latch, bus contention detection, and odd-inversion oscillation detection.

## Core Mechanism
Event-driven netlist evaluator in `src/logic_engine.js` paired with static DFS cycle parity analysis and interactive Canvas workbench (`index.html`).

## Key Results & Verification
All 11 Node.js engine tests pass, covering truth tables, half-adder, D-latch memory, bus contention (`X`), and 3-inverter ring oscillator detection.

## Quick Start & Tests
```bash
# Run tests
node tests/test_logic_engine.js
```
Entry point: `index.html`

## Verified References
- https://github.com/hneemann/digital
- https://github.com/circuitverse/circuitverse
- https://github.com/logisim-evolution/logisim-evolution

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
