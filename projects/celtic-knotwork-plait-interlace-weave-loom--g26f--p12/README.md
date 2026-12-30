# Celtic Knotwork Plait & Mercat Break-Wall Interlace Weave Loom

**Batch**: `20261231-g26f` | **Slot**: `P12` | **Domain**: `B` | **Category**: `visual_art` | **Status**: `V3`

## Overview
Mathematical Celtic knotwork generator based on Mercat's medial-graph break-wall method with exact gcd(cols, rows) strand topology, two-pass interlaced SVG export, and interactive HTML5 Canvas loom.

## Quick Start & Verification
```bash
# Open web/index.html in a modern browser
node --check web/app.js
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Upgraded export_svg() to two-pass under/over interlaced <line> casing matching the Canvas weave instead of flat unbroken polygons.
- Decoupled Ribbon Width slider from wall clearing in web/app.js so adjusting ribbon thickness preserves user-placed break-walls, and added v_walls unit test.

## Verified References
- [Wikipedia — Celtic knot](https://en.wikipedia.org/wiki/Celtic_knot)
- [Kaplan & Cohen (2003) — Computer Generated Celtic Design (Eurographics PDF)](http://www.matt-kaplan.com/npr/knots/Knot_elec.pdf)
- [Cromwell (1993) — Celtic knotwork: mathematical art](https://www.researchgate.net/publication/225719475_Celtic_knotwork_mathematical_art)
- [Mercat (1997/2001) — Les entrelacs des enluminures celtes](https://www.researchgate.net/publication/281420839_Les_entrelacs_des_enluminures_celtes)
