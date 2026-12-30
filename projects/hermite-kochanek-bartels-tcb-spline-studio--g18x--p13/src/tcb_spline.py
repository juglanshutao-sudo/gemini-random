"""Kochanek-Bartels (TCB) Cubic Hermite Spline Evaluator (V2 Hardened)."""
from __future__ import annotations

import numpy as np


def compute_tcb_tangents(pts: np.ndarray, tension: float = 0.0, continuity: float = 0.0, bias: float = 0.0):
    pts = np.asarray(pts, dtype=np.float64)
    n = len(pts)
    if n < 2:
        raise ValueError("Need at least 2 control points")
    for name, val in (("tension", tension), ("continuity", continuity), ("bias", bias)):
        if not (-1.0 <= float(val) <= 1.0):
            raise ValueError(f"{name} must be in [-1, 1]")
    t, c, b = float(tension), float(continuity), float(bias)
    ds = np.zeros_like(pts)
    dd = np.zeros_like(pts)
    for i in range(n):
        prev_d = pts[i] - pts[i - 1] if i > 0 else pts[1] - pts[0]
        next_d = pts[i + 1] - pts[i] if i < n - 1 else pts[-1] - pts[-2]
        # Zero tangents on coincident adjacent points to eliminate phantom bowing loops
        if (i > 0 and np.linalg.norm(prev_d) < 1e-12) or (i < n - 1 and np.linalg.norm(next_d) < 1e-12):
            continue
        ds[i] = 0.5 * (1 - t) * (1 + b) * (1 + c) * prev_d + 0.5 * (1 - t) * (1 - b) * (1 - c) * next_d
        dd[i] = 0.5 * (1 - t) * (1 + b) * (1 - c) * prev_d + 0.5 * (1 - t) * (1 - b) * (1 + c) * next_d
    return ds, dd


def eval_hermite_segment(p0: np.ndarray, p1: np.ndarray, m0: np.ndarray, m1: np.ndarray, u: np.ndarray) -> np.ndarray:
    u = np.asarray(u, dtype=np.float64)[:, None]
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1


def sample_tcb_spline(pts: np.ndarray, tension: float = 0.0, continuity: float = 0.0, bias: float = 0.0, samples_per_seg: int = 24) -> np.ndarray:
    if samples_per_seg < 1:
        raise ValueError("samples_per_seg must be >= 1")
    ds, dd = compute_tcb_tangents(pts, tension, continuity, bias)
    u = np.linspace(0.0, 1.0, samples_per_seg, endpoint=False)
    segs = [eval_hermite_segment(pts[i], pts[i + 1], ds[i], dd[i + 1], u) for i in range(len(pts) - 1)]
    segs.append(pts[-1:].copy())
    return np.vstack(segs)
