# Review & Remediation Log — P13 (delaunay-bowyer-watson-mesh-studio--g12r--p13)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Normalized input coordinates into [-1, 1] and switched to scale-relative circumcircle tolerances, fixing small-scale (1e-5) interior-point loss.
- Added scale-relative duplicate point deduplication returning duplicatesRemoved and upgraded index.html to interactive click-to-insert SVG with live invariant badge.

## Post-Remediation Verification

Node ESM V2 tests PASS: small-scale 1e-5 coordinates triangulate into 3 valid Delaunay triangles (passing empty-circumcircle invariant), and coincident duplicate points are cleanly deduplicated.
