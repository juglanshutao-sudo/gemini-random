# Vasarely Op-Art Spherical & Saddle Optical Illusion Grid Interactive Studio

- **Batch**: `20270102-g54d` | **Slot**: `P12` | **Category**: `interactive_application` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Procedural spherical-bulge and hyperbolic-saddle optical-distortion checkerboard generator with radial depth luminance shading (`preview.png`) plus real-time HTML5 Canvas interactive studio (`index.html`).

## Reference Projects & Gap Analysis
1. Victor Vasarely Vega Series Geometric Op-Art
2. Shadertoy Spherical Lens Warp Shaders
3. Processing / p5.js Optical Illusion Grids

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/vasarely_opart.py && python3 -m unittest tests/test_vasarely_opart.py -v
```
