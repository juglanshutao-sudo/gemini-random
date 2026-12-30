"""Rational Quadratic & Arbitrary-Degree Bezier Curves in Homogeneous Coordinates."""
from __future__ import annotations

import math
import numpy as np


def eval_rational_bezier(pts: np.ndarray, weights: np.ndarray, t: float) -> np.ndarray:
    """Evaluate rational Bezier curve via homogeneous De Casteljau."""
    if not (0.0 <= t <= 1.0):
        raise ValueError("t must lie in [0, 1]")
    pts = np.asarray(pts, dtype=np.float64)
    w = np.asarray(weights, dtype=np.float64)
    if pts.shape[0] < 2 or pts.shape[0] != w.shape[0]:
        raise ValueError("Control points and weights must match and have length >= 2")
    if np.any(w <= 0.0):
        raise ValueError("Weights must be strictly positive")
    # Homogeneous lift (w*x, w*y, w)
    hom = np.column_stack([pts * w[:, None], w])
    for r in range(1, hom.shape[0]):
        hom = (1.0 - t) * hom[:-1] + t * hom[1:]
    p = hom[0]
    return p[:-1] / p[-1]


def quarter_circle_arc(num_samples: int = 65) -> np.ndarray:
    """Exact quarter unit circle using quadratic rational Bezier with middle weight w1 = sqrt(2)/2."""
    pts = np.array([[1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], dtype=np.float64)
    w = np.array([1.0, math.sqrt(0.5), 1.0], dtype=np.float64)
    ts = np.linspace(0.0, 1.0, num_samples)
    return np.array([eval_rational_bezier(pts, w, float(t)) for t in ts])
