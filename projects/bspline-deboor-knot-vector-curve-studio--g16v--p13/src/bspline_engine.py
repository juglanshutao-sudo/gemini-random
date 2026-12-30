"""B-Spline Cox-de Boor Basis & O(p^2) Iterative de Boor Curve Evaluation Engine (V2)."""
from __future__ import annotations
from typing import Optional
import numpy as np


def open_uniform_knots(n_ctrl: int, degree: int) -> np.ndarray:
    if degree < 1 or degree >= n_ctrl:
        raise ValueError("Require 1 <= degree < n_ctrl.")
    n_knots = n_ctrl + degree + 1
    n_int = n_knots - 2 * (degree + 1)
    interior = np.linspace(0.0, 1.0, n_int + 2)[1:-1] if n_int > 0 else np.array([])
    return np.concatenate([np.zeros(degree + 1), interior, np.ones(degree + 1)])


def _validate_knots(knots: np.ndarray, n_ctrl: int, degree: int):
    if len(knots) != n_ctrl + degree + 1:
        raise ValueError(f"Expected {n_ctrl + degree + 1} knots, got {len(knots)}.")
    if np.any(np.diff(knots) < -1e-12):
        raise ValueError("Knot vector must be non-decreasing.")


def cox_de_boor_basis(i: int, p: int, u: float, knots: np.ndarray) -> float:
    if p == 0:
        if knots[i] <= u < knots[i + 1]:
            return 1.0
        if u == knots[-1] and knots[i] < knots[i + 1] == knots[-1]:
            return 1.0
        return 0.0
    d1 = knots[i + p] - knots[i]
    d2 = knots[i + p + 1] - knots[i + 1]
    t1 = ((u - knots[i]) / d1) * cox_de_boor_basis(i, p - 1, u, knots) if d1 > 1e-12 else 0.0
    t2 = ((knots[i + p + 1] - u) / d2) * cox_de_boor_basis(i + 1, p - 1, u, knots) if d2 > 1e-12 else 0.0
    return t1 + t2


def de_boor_eval_point(ctrl_pts: np.ndarray, degree: int, knots: np.ndarray, u: float) -> np.ndarray:
    """True O(p^2) iterative de Boor algorithm for a single parameter u."""
    n = len(ctrl_pts)
    p = degree
    u_min, u_max = float(knots[p]), float(knots[n])
    if u >= u_max:
        return np.array(ctrl_pts[-1], dtype=np.float64, copy=True)
    if u <= u_min:
        return np.array(ctrl_pts[0], dtype=np.float64, copy=True)
    # Find knot span k such that knots[k] <= u < knots[k+1]
    k = int(np.searchsorted(knots, u, side="right")) - 1
    k = max(p, min(n - 1, k))
    d = np.array([ctrl_pts[j + k - p] for j in range(p + 1)], dtype=np.float64)
    for r in range(1, p + 1):
        for j in range(p, r - 1, -1):
            denom = knots[j + 1 + k - r] - knots[j + k - p]
            alpha = (u - knots[j + k - p]) / denom if abs(denom) > 1e-12 else 0.0
            d[j] = (1.0 - alpha) * d[j - 1] + alpha * d[j]
    return d[p]


def evaluate_bspline(ctrl_pts: np.ndarray, degree: int = 3, n_samples: int = 100, knots: Optional[np.ndarray] = None) -> np.ndarray:
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    n = len(pts)
    if knots is None:
        knots = open_uniform_knots(n, degree)
    else:
        knots = np.asarray(knots, dtype=np.float64)
        _validate_knots(knots, n, degree)
    us = np.linspace(float(knots[degree]), float(knots[n]), n_samples)
    return np.vstack([de_boor_eval_point(pts, degree, knots, float(u)) for u in us])
