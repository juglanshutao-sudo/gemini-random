# Masyu Pearl-Loop CSP Solver & Interactive Studio

- **Batch / Slot**: `20261231-g23c` / `P11`
- **Domain**: `A` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Exact backtracking CSP Masyu single-loop solver with premature-subtour pruning, strict grid/pearl validator, and interactive Canvas edge-toggling studio.

## V2 Adversarial Review & Remediation Highlights
Added grid bounds and pearl-type ('W'/'B') validation; added premature closed-subtour pruning in solve_masyu; upgraded web/app.js from static loop render to interactive click-to-toggle edges with Solve/Clear/Validate controls.

## Environment & Visual Verification Note
- Interactive web/app.js syntax-checked via node --check; headless browser screenshot status: blocked_by_sandbox_chromium_zygote.

## Verified Reference Projects & Literature
- https://en.wikipedia.org/wiki/Masyu
- https://www.nikoli.co.jp/en/puzzles/masyu/
- https://www.researchgate.net/publication/2532689_Pearl_Puzzles_are_NP-complete

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
