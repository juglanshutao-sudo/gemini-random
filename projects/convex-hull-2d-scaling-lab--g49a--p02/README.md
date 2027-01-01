# 2D Convex Hull 4-Algorithm Scaling Lab

- **Batch / Slot**: `20270101-g49a` / `P02`
- **Category**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Pure-Python empirical scaling lab comparing Andrew's Monotone Chain, Graham Scan, Quickhull, and Jarvis March (Gift Wrapping) across uniform square, perturbed circle perimeter (h=n), and Gaussian disk distributions with exact-arithmetic orientation predicates.

## Reference Projects & Gap Analysis
- [SciPy spatial.ConvexHull (Qhull)](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.ConvexHull.html) — **Gap**: C-compiled n-D Qhull wrapper without pure-Python educational comparison of Andrew vs. Graham vs. Quickhull vs. Jarvis output-sensitive O(nh) scaling.
- [CGAL 2D Convex Hulls](https://doc.cgal.org/latest/Convex_hull_2/index.html) — **Gap**: Heavy C++ computational geometry kernel rather than a lightweight reproducible Python scaling benchmark with IQR telemetry.
- [Shapely convex_hull (GEOS)](https://github.com/shapely/shapely) — **Gap**: GIS geometry library exposing a single hull implementation without multi-distribution algorithmic crossover experiments.

## V2 Verified Highlights & Remediation
- Uniform square (n=3000, hull_med=24): Andrew (11.4894 ms) and Quickhull (14.7191 ms) beat Graham (36.3931 ms) and Jarvis (56.3825 ms).
- Circle perimeter (n=3000, hull_med=3000): Andrew (8.7000 ms [8.6668, 9.0223]) beats Graham (24.9799 ms) and Quickhull (71.1901 ms, 8.2x); Jarvis capped at n=700 already reaches 292.9455 ms [292.4297, 293.0369].
- Gaussian disk (n=3000, hull_med=12): Quickhull (11.4998 ms) and Andrew (11.6450 ms) lead Jarvis (23.8492 ms) and Graham (27.4951 ms).
- R1/R2/R3 V2 fixes: replaced float-overflowing squared-distance with math.hypot (fixing 1e155 OverflowError), used exact Fraction orientation on near-collinear large-magnitude floats, added seed-dependent angular jitter to circle_perimeter, switched x-axis to log scale with clean ticks, and added all-5-instance cross-algorithm hull verification.

## Benchmark Visualization
![Benchmark Scaling](assets/benchmark.png)

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/benchmark.py
```

## Review & Verification
- **Adversarial Review**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
