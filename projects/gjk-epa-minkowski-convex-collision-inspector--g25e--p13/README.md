# GJK + EPA Minkowski Difference Convex Polygon Collision Inspector

> Batch `20261231-g25e` · Slot `P13` · Domain `D` · Category `interactive` · Stage `V3`

## Overview
Dual-viewport interactive 2D convex collision inspector (Python core + HTML5 Canvas) computing Gilbert-Johnson-Keerthi (GJK) intersection, Minkowski difference A - B convex hull, and Expanding Polytope Algorithm (EPA) Minimum Translation Vector (MTV).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
node --check web/app.js && python3 -m http.server 8000 --directory web
```

## V2 Adversarial Review Highlights

- Closed R5 P0 by handling collinear/origin-on-segment 2-simplex cases in both Python and JS GJK (with zero-vector fallback).
- Guarded EPA against duplicate vertex insertion and zero-length edges; added touching-boundary and concentric-polygon unit tests.

## Authoritative References

- [Gilbert, Johnson & Keerthi (1988), A Fast Procedure for Computing the Distance Between Complex Objects](https://graphics.stanford.edu/courses/cs448b-00-winter/papers/gilbert.pdf)
- [van den Bergen (2001), Proximity Queries and Penetration Depth Computation on 3D Game Objects](https://graphics.stanford.edu/courses/cs468-01-fall/Papers/van-den-bergen.pdf)
- [Gilbert–Johnson–Keerthi distance algorithm — Wikipedia](https://en.wikipedia.org/wiki/Gilbert%E2%80%93Johnson%E2%80%93Keerthi_distance_algorithm)
