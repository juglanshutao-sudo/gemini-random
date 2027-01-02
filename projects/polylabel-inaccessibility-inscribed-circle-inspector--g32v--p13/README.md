# Polylabel Pole-of-Inaccessibility & Quadtree Inscribed Circle Inspector

- **Batch / Slot**: `20261231-g32v` / `P13`
- **Category**: `E` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `web/index.html`

## Overview
Interactive HTML5 Canvas computational geometry inspector visualizing Mapbox's Polylabel quadtree branch-and-bound Pole of Inaccessibility algorithm vs polygon centroid on concave and holed polygons.

## Core Mechanism
Max-heap quadtree priority queue with early-exit optimality bound termination (`max_d - best_d <= precision`), signed point-to-polygon distance across outer rings and holes, hole-aware area-weighted centroid, and interactive JS binary MaxHeap visualizer.

## Reference Projects & Gap Analysis
- https://github.com/mapbox/polylabel
- https://github.com/stefda/polylabel
- https://github.com/MatthewLeeCode/visual-center
- https://github.com/jolars/polylabelr
- https://github.com/oberbichler/PolylabelNet

**Gap Analysis**: Production polylabel libraries act as black boxes without exposing the quadtree subdivision cells or contrasting centroid failure on concave/holed regions. This inspector visualizes every probed cell alongside the exact inscribed circle and centroid.

## V2 Remediation Highlights
Replaced continue with early-exit break once heap upper bound satisfies precision, added hole-aware signed-area centroid, strict precision/ring validation, and replaced O(N log N) JS array sort with an O(log N) binary MaxHeap.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
