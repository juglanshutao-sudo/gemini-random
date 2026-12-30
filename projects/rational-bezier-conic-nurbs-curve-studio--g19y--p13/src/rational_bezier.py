"""Rational Bezier Curves & Conic Classifier (V2 — finiteness guards & exact conic invariant)."""
from __future__ import annotations

import math
import numpy as np


def classify_conic(w0: float, w1: float, w2: float, tol: float = 1e-9) -> str:
    if not all(math.isfinite(x) and x > 0.0 for x in (w0, w1, w2)):
        raise ValueError("Weights must be finite and strictly positive")
    inv = (w1 * w1) / (w0 * w2)
    if abs(inv - 1.0) <= tol:
        return "parabola"
    return "ellipse" if inv < 1.0 else "hyperbola"


def eval_rational_bezier(pts: np.ndarray, weights: np.ndarray, t: float) -> np.ndarray:
    if not math.isfinite(t) or not (0.0 <= t <= 1.0):
        raise ValueError("t must be finite and in [0, 1]")
    pts = np.asarray(pts, dtype=np.float64)
    w = np.asarray(weights, dtype=np.float64)
    if pts.ndim != 2 or w.ndim != 1 or pts.shape[0] < 2 or pts.shape[0] != w.shape[0]:
        raise ValueError("Control points (k, d) and weights (k,) must match with k >= 2")
    if not (np.all(np.isfinite(pts)) and np.all(np.isfinite(w))) or np.any(w <= 0.0):
        raise ValueError("Control points and weights must be finite with strictly positive weights")
    hom = np.column_stack([pts * w[:, None], w])
    for _ in range(1, hom.shape[0]):
        hom = (1.0 - t) * hom[:-1] + t * hom[1:]
    p = hom[0]
    return p[:-1] / p[-1]


def quarter_circle_arc(num_samples: int = 65) -> np.ndarray:
    if num_samples < 2:
        raise ValueError("num_samples must be >= 2")
    pts = np.array([[1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], dtype=np.float64)
    w = np.array([1.0, math.sqrt(0.5), 1.0], dtype=np.float64)
    return np.array([eval_rational_bezier(pts, w, float(t)) for t in np.linspace(0.0, 1.0, num_samples)])
