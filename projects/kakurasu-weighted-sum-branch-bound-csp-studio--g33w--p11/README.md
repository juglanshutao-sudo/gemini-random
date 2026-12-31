# Kakurasu Weighted-Sum Branch-and-Bound CSP Studio

- **Batch / Slot**: `20261231-g33w` / `P11`
- **Category**: `A` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HTML5 Canvas Kakurasu logic puzzle studio backed by a branch-and-bound CSP solver with suffix-sum pruning in both Python and JavaScript.

## Verified Results & Verification Notes

Python `unittest` verified 5x5 CSP solving and non-binary (`2`, `True`) rejection; `web/app.js` passed `node --check`.

## Interactive Browser Experience

Open `web/index.html` directly in a browser (zero external build steps).

## Reference Projects & Gap Analysis

- [zcogswell/kakurasu_solver](https://github.com/zcogswell/kakurasu_solver) — CLI-only solver reading `conf.json` without an interactive browser board or strict binary-domain verification.
- [shlomif/lp-based-puzzle-solvers](https://github.com/shlomif/lp-based-puzzle-solvers) — Requires external `lp_solve` ILP binaries rather than zero-dependency pure Python/JS branch-and-bound CSP.
- [petertseng/kakurasu](https://github.com/petertseng/kakurasu) — Crystal CLI subset enumerator without interactive playable Canvas UI or live row/column clue highlighting.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Enforced strict binary `{0, 1}` cell domain (rejecting `2` and `bool`) in `verify_kakurasu`, and replaced unconditional `1 << cols` enumeration with recursive pruned subset-sum + `cols <= 20` guard.
- Ported `suffixMax` lower-bound pruning, unsolvable status messaging, and CSS-scaled canvas click coordinates (`canvas.width / rect.width`) into `web/app.js`.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
