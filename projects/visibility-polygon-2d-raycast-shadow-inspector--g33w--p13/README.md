# 2D Visibility Polygon & Raycast Shadow Inspector

- **Batch / Slot**: `20261231-g33w` / `P13`
- **Category**: `E` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive 2D raycast visibility-polygon and dynamic shadow inspector with corner/boundary-safe ray intersection and Shoelace area verification.

## Verified Results & Verification Notes

Python `unittest` verified exact `100.0` visibility area for both interior `(5, 5)` and corner `(0, 0)` origins; `web/app.js` passed `node --check`.

## Interactive Browser Experience

Open `web/index.html` directly in a browser (zero external build steps).

## Reference Projects & Gap Analysis

- [Red Blob Games 2D Visibility](https://www.redblobgames.com/articles/visibility/) — Authoritative interactive article; our project pairs a standalone browser inspector with a reusable Python geometry library and corner-origin regression tests.
- [lucemia/game-dna](https://github.com/lucemia/game-dna) — Game-engine snippet collection without dedicated boundary-origin wedge closure or CSS-scaled Canvas pointer tracking.
- [sq/Illuminant](https://github.com/sq/Illuminant) — JavaScript lighting demo without paired Python exact Shoelace area verification or explicit bounding-box clipping API.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Filtered `t <= eps` self-intersections, inserted origin `(ox, oy)` across boundary/corner angular gaps `>= pi`, and added optional `bounds` clipping in `src/visibility.py` (restoring exact area `100.0` at corner `(0, 0)`).
- Scaled pointer coordinates by `canvas.width / rect.width` and clamped light position inside the room boundary in `web/app.js`.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
