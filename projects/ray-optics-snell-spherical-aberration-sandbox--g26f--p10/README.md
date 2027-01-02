# 2D Ray Optics, Snell's Law & Spherical Aberration Interactive Sandbox

**Batch**: `20261231-g26f` | **Slot**: `P10` | **Domain**: `A` | **Category**: `interactive` | **Status**: `V3`

## Overview
Exact 2D vector Snell refraction, total internal reflection (TIR), chromatic dispersion, and longitudinal spherical aberration sandbox with Python physics core and HTML5 Canvas laboratory.

## Quick Start & Verification
```bash
# Open web/index.html in a modern browser
node --check web/app.js
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Added __post_init__ geometry validation on BiconvexLens rejecting crossed surfaces (thickness < 2*sag) and invalid apertures (aperture >= radius).
- Aligned web paraxial probe height to y=1.0 matching Python core, added explicit n_glass==1.0 guard, and added aperture-miss + geometry-guard unit tests.

## Verified References
- [Wikipedia — Snell's law](https://en.wikipedia.org/wiki/Snell%27s_law)
- [Wikipedia — Spherical aberration](https://en.wikipedia.org/wiki/Spherical_aberration)
- [Wikipedia — Optical aberration](https://en.wikipedia.org/wiki/Optical_aberration)
