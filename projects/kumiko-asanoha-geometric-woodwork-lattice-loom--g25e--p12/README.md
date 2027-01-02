# Japanese Kumiko Asanoha Geometric Woodwork Lattice Loom

> Batch `20261231-g25e` · Slot `P12` · Domain `B` · Category `visual_art` · Stage `V3`

## Overview
Parametric Japanese Kumiko nail-less woodwork lattice generator (Asanoha hemp leaf, Goma sesame, Sakura blossom) with interactive Hinoki/Sugi/Walnut Canvas loom, woodworking bill-of-materials (BOM) miter cut list, and standalone SVG export.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
node --check web/app.js && python3 -m http.server 8000 --directory web
```

## V2 Adversarial Review Highlights

- Corrected sakura_bridge miter bevel angle from 67.5 deg to geometrically exact 60.0 deg in both Python and JS.
- Added positive dimension validation in generate_kumiko_lattice, matched frame stroke widths in JS SVG export, and revoked exported Blob ObjectURLs.

## Authoritative References

- [Kumiko (woodworking) — Wikipedia](https://en.wikipedia.org/wiki/Kumiko_(woodworking))
- [Truncated hexagonal tiling (Asanoha / kisdeltille) — Wikipedia](https://en.wikipedia.org/wiki/Truncated_hexagonal_tiling)
- [kumiko.info — Named Jigumi Patterns Index](https://kumiko.info/patterns.html)
- [Kumiko4U — Asanoha Infill Part Dimensions & Angles](https://kumiko4u.com/tools/asanoha/)
