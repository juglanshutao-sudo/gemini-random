"""Centripetal / Uniform / Chordal Catmull-Rom Spline & Arc-Length Engine."""
from __future__ import annotations

import argparse
import json
import math
from typing import List, Sequence, Tuple

import numpy as np

Point = Tuple[float, float]


def _knot_next(ti: float, p0: np.ndarray, p1: np.ndarray, alpha: float) -> float:
    dist = float(np.linalg.norm(p1 - p0))
    return ti + max(dist, 1e-9) ** alpha


def eval_catmull_rom_segment(
    p0: Point, p1: Point, p2: Point, p3: Point, alpha: float = 0.5, samples: int = 40
) -> np.ndarray:
    """Barry-Goldman pyramidal evaluation of a Catmull-Rom segment between p1 and p2."""
    if samples < 2:
        raise ValueError("samples must be >= 2")
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha must be in [0, 1]")
    P0, P1, P2, P3 = (np.asarray(p, dtype=np.float64) for p in (p0, p1, p2, p3))
    if float(np.linalg.norm(P2 - P1)) < 1e-12:
        return np.repeat(P1[None, :], samples, axis=0)
    if float(np.linalg.norm(P1 - P0)) < 1e-12:
        P0 = 2.0 * P1 - P2
    if float(np.linalg.norm(P3 - P2)) < 1e-12:
        P3 = 2.0 * P2 - P1
    t0 = 0.0
    t1 = _knot_next(t0, P0, P1, alpha)
    t2 = _knot_next(t1, P1, P2, alpha)
    t3 = _knot_next(t2, P2, P3, alpha)

    ts = np.linspace(t1, t2, samples)
    out = np.zeros((samples, 2), dtype=np.float64)
    for i, t in enumerate(ts):
        A1 = ((t1 - t) / (t1 - t0)) * P0 + ((t - t0) / (t1 - t0)) * P1
        A2 = ((t2 - t) / (t2 - t1)) * P1 + ((t - t1) / (t2 - t1)) * P2
        A3 = ((t3 - t) / (t3 - t2)) * P2 + ((t - t2) / (t3 - t2)) * P3
        B1 = ((t2 - t) / (t2 - t0)) * A1 + ((t - t0) / (t2 - t0)) * A2
        B2 = ((t3 - t) / (t3 - t1)) * A2 + ((t - t1) / (t3 - t1)) * A3
        C = ((t2 - t) / (t2 - t1)) * B1 + ((t - t1) / (t2 - t1)) * B2
        out[i] = C
    return out


def sample_polyline_arclength(points: np.ndarray, n_uniform: int) -> np.ndarray:
    if len(points) == 0 or n_uniform < 1:
        raise ValueError('points must be non-empty and n_uniform >= 1')
    """Reparameterize a dense polyline to uniform arc-length spacing."""
    diffs = np.diff(points, axis=0)
    seg_lens = np.linalg.norm(diffs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total = float(cum[-1])
    if total <= 1e-12:
        return np.repeat(points[:1], n_uniform, axis=0)
    targets = np.linspace(0.0, total, n_uniform)
    out = np.zeros((n_uniform, 2), dtype=np.float64)
    for i, s in enumerate(targets):
        idx = int(np.searchsorted(cum, s, side="right")) - 1
        idx = max(0, min(idx, len(seg_lens) - 1))
        denom = max(float(seg_lens[idx]), 1e-12)
        u = (s - cum[idx]) / denom
        out[i] = (1.0 - u) * points[idx] + u * points[idx + 1]
    return out


def max_discrete_curvature(points: np.ndarray) -> float:
    """Estimate maximum discrete curvature kappa along a polyline."""
    if len(points) < 3:
        return 0.0
    kmax = 0.0
    for i in range(1, len(points) - 1):
        a = points[i] - points[i - 1]
        b = points[i + 1] - points[i]
        c = points[i + 1] - points[i - 1]
        la, lb, lc = np.linalg.norm(a), np.linalg.norm(b), np.linalg.norm(c)
        denom = la * lb * lc
        if denom > 1e-12:
            area2 = abs(a[0] * b[1] - a[1] * b[0])
            kmax = max(kmax, 2.0 * area2 / denom)
    return float(kmax)


def main() -> None:
    ap = argparse.ArgumentParser(description="Catmull-Rom Parametrization Comparison")
    ap.add_argument("--samples", type=int, default=80)
    args = ap.parse_args()
    pts = [(0.0, 0.0), (0.05, 1.0), (1.0, 1.0), (1.05, 0.0)]
    res = {}
    for name, alpha in [("uniform", 0.0), ("centripetal", 0.5), ("chordal", 1.0)]:
        curve = eval_catmull_rom_segment(*pts, alpha=alpha, samples=args.samples)
        reparam = sample_polyline_arclength(curve, 20)
        steps = np.linalg.norm(np.diff(reparam, axis=0), axis=1)
        res[name] = {
            "max_curvature": max_discrete_curvature(curve),
            "arclength_step_cv": float(np.std(steps) / max(np.mean(steps), 1e-12)),
        }
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
