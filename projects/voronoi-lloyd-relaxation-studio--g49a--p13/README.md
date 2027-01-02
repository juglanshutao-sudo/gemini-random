# Voronoi Diagram & Lloyd Relaxation Studio

- **Batch / Slot**: `20270101-g49a` / `P13`
- **Category**: `D` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Interactive HiDPI Canvas Voronoi tessellation and Lloyd relaxation studio supporting Euclidean (L2), Manhattan (L1), and Chebyshev (L_inf) metrics, exact coordinate-wise median updates for L1, and convergence energy telemetry.

## Reference Projects & Gap Analysis
- [d3-delaunay](https://github.com/d3/d3-delaunay) — **Gap**: Euclidean-only Delaunay/Voronoi library without built-in L1/L_inf metric comparison, Lloyd relaxation energy tracking, or paired Python engine.
- [SciPy spatial.Voronoi](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.Voronoi.html) — **Gap**: Offline Qhull wrapper without interactive Canvas site dragging, L1 coordinate-wise median Lloyd updates, or real-time convergence plotting.
- [CGAL 2D Voronoi Diagram](https://doc.cgal.org/latest/Voronoi_diagram_2/index.html) — **Gap**: C++ library without a zero-dependency browser studio.

## V2 Verified Highlights & Remediation
- Discrete Voronoi partition & Lloyd relaxation supporting L2 (centroid mean), L1 (coordinate-wise median minimizing L1 energy), and L_inf metrics with per-step movement/energy telemetry.
- R5 V2 hardening: added `syncHiDPI()` to `web/app.js` for crisp Retina rendering, upgraded L1 Lloyd update from arithmetic mean to exact coordinate-wise median, and added `NaN`/grid-size validation.
- Verified with `unittest` and `node --check web/app.js`.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
