# Wireworld 4-State Cellular Automaton Logic Loom

- **Batch / Slot**: `20261231-g23c` / `P12`
- **Domain**: `B` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Deterministic 4-state Wireworld engine with verified period-8 clock, directional diode rectification, and OR gate truth-table circuits plus interactive Canvas editor.

## V2 Adversarial Review & Remediation Highlights
Fixed 8-cell clock loop period (exact period 8) and added input validation; added canonical Diode (forward/reverse) & OR gate circuits with full truth-table tests; upgraded web/app.js with dynamic scaling, click-to-paint cells, Pause/Step/Reset, and preset selector.

## Environment & Visual Verification Note
- Interactive web/app.js syntax-checked via node --check; headless browser screenshot status: blocked_by_sandbox_chromium_zygote.

## Verified Reference Projects & Literature
- https://en.wikipedia.org/wiki/Wireworld
- https://www.quinapalus.com/wi-index.html
- https://www.quinapalus.com/wires0.html
- https://mathworld.wolfram.com/WireWorld.html

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
