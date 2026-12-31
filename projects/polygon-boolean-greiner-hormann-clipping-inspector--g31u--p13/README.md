# Greiner-Hormann Polygon Boolean Clipping Inspector

**Batch**: `20261231-g31u` | **Slot**: `P13` | **Category**: `E` | **Stage**: `V3`

## Overview
Python and live browser-JS implementation of Greiner-Hormann polygon boolean operations (Intersection, Union, Difference) with symbolic degeneracy handling and interactive draggable polygon inspection.

## Core Mechanism
Doubly-linked intersection-node ring traversal with boundary-aware point-in-polygon testing, deterministic micro-perturbation on collinear/vertex-on-edge degeneracies, and live JS clipping with real-time area readout.

## Reference Projects & Gap Analysis
- https://github.com/w8r/GreinerHormann
- https://github.com/tcql/greiner-hormann
- https://github.com/Fribur/FosterHormannPopaClipping

**Gap Analysis**: Classic Greiner-Hormann implementations fail silently on collinear overlapping edges or vertex-on-edge touches; this V2 inspector detects degeneracies, applies deterministic perturbation, and renders live boolean results in the browser.

## Verified V2 Results & Testing
- **Tests**: 2/2 `unittest` (covering overlapping, collinear, and vertex-on-edge cases) + `node --check web/app.js` passed.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P13` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Added boundary-aware `point_in_polygon` and deterministic micro-perturbation fixing collinear overlapping squares (exact area 2.0) and vertex-on-edge cases; ported live Greiner-Hormann boolean clipping (`∩`, `∪`, `\`) and area readout into `web/app.js`.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `web/index.html`
