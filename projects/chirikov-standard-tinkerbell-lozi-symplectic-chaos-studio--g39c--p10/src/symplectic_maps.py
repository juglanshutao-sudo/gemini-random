"""Symplectic & Chaotic 2D Maps: Chirikov Standard, Tinkerbell, Lozi (V2 hardened)."""
from __future__ import annotations
import math
import numpy as np


def _chk_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        raise ValueError(f"{name} must be finite real")
    return float(val)


def _chk_steps(steps: int) -> int:
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ValueError("steps must be int >= 1")
    return int(steps)


def chirikov_orbit(p0: float, th0: float, K: float = 0.9716, steps: int = 500) -> np.ndarray:
    p = _chk_finite(p0, "p0")
    th = _chk_finite(th0, "th0")
    K = _chk_finite(K, "K")
    steps = _chk_steps(steps)
    two_pi = 2.0 * math.pi
    out = np.empty((steps, 2), dtype=np.float64)
    for i in range(steps):
        p = (p + K * math.sin(th)) % two_pi
        th = (th + p) % two_pi
        out[i] = (th, p)
    return out


def chirikov_jacobian_det(th: float, K: float = 0.9716) -> float:
    th = _chk_finite(th, "th")
    K = _chk_finite(K, "K")
    j11 = 1.0 + K * math.cos(th)
    j12 = 1.0
    j21 = K * math.cos(th)
    j22 = 1.0
    return float(j11 * j22 - j12 * j21)


def tinkerbell_orbit(x0: float = -0.72, y0: float = -0.64, a: float = 0.9, b: float = -0.6013, c: float = 2.0, d: float = 0.5, steps: int = 2000) -> np.ndarray:
    x = _chk_finite(x0, "x0")
    y = _chk_finite(y0, "y0")
    a, b, c, d = _chk_finite(a, "a"), _chk_finite(b, "b"), _chk_finite(c, "c"), _chk_finite(d, "d")
    steps = _chk_steps(steps)
    pts = []
    for _ in range(steps):
        xn = x * x - y * y + a * x + b * y
        yn = 2.0 * x * y + c * x + d * y
        if not (math.isfinite(xn) and math.isfinite(yn)) or abs(xn) > 1e6 or abs(yn) > 1e6:
            break
        x, y = xn, yn
        pts.append((x, y))
    return np.asarray(pts, dtype=np.float64) if pts else np.empty((0, 2), dtype=np.float64)


def lozi_orbit(x0: float = 0.0, y0: float = 0.0, a: float = 1.7, b: float = 0.5, steps: int = 2000) -> np.ndarray:
    x = _chk_finite(x0, "x0")
    y = _chk_finite(y0, "y0")
    a, b = _chk_finite(a, "a"), _chk_finite(b, "b")
    steps = _chk_steps(steps)
    pts = []
    for _ in range(steps):
        xn = 1.0 - a * abs(x) + y
        yn = b * x
        if not (math.isfinite(xn) and math.isfinite(yn)) or abs(xn) > 1e6 or abs(yn) > 1e6:
            break
        x, y = xn, yn
        pts.append((x, y))
    return np.asarray(pts, dtype=np.float64) if pts else np.empty((0, 2), dtype=np.float64)
