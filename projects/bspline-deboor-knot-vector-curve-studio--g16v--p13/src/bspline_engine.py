"""B-Spline Curve Engine via Cox-de Boor Basis Recursion & de Boor's Evaluation Algorithm."""
from __future__ import annotations
from typing import List
import numpy as np


def clamped_uniform_knots(n_ctrl: int, degree: int) -> np.ndarray:
    """Clamped (open) uniform knot vector on [0, 1] of length n_ctrl + degree + 1."""
    if degree < 1 or degree >= n_ctrl:
        raise ValueError(f"Require 1 <= degree < n_ctrl, got degree={degree}, n_ctrl={n_ctrl}")
    m = n_ctrl + degree + 1
    n_internal = m - 2 * (degree + 1)
    internal = np.linspace(0.0, 1.0, n_internal + 2)[1:-1] if n_internal > 0 else np.array([], dtype=float)
    return np.concatenate([np.zeros(degree + 1), internal, np.ones(degree + 1)])


def cox_de_boor_basis(i: int, p: int, u: float, knots: np.ndarray) -> float:
    """Evaluate B-spline basis function N_{i,p}(u) with right-endpoint clamping."""
    if p == 0:
        if knots[i] <= u < knots[i + 1]:
            return 1.0
        if u == knots[-1] and knots[i] < knots[i + 1] and knots[i + 1] == knots[-1]:
            return 1.0
        return 0.0
    d1 = knots[i + p] - knots[i]
    d2 = knots[i + p + 1] - knots[i + 1]
    t1 = ((u - knots[i]) / d1) * cox_de_boor_basis(i, p - 1, u, knots) if d1 > 0.0 else 0.0
    t2 = ((knots[i + p + 1] - u) / d2) * cox_de_boor_basis(i + 1, p - 1, u, knots) if d2 > 0.0 else 0.0
    return float(t1 + t2)


def evaluate_bspline(ctrl_pts: np.ndarray, degree: int, n_samples: int = 100, knots: np.ndarray | None = None) -> np.ndarray:
    pts = np.asarray(ctrl_pts, dtype=float)
    n = len(pts)
    if knots is None:
        knots = clamped_uniform_knots(n, degree)
    us = np.linspace(float(knots[degree]), float(knots[n]), n_samples)
    out = np.zeros((n_samples, pts.shape[1]), dtype=float)
    for k, u in enumerate(us):
        weights = np.array([cox_de_boor_basis(i, degree, float(u), knots) for i in range(n)], dtype=float)
        out[k] = weights @ pts
    return out
