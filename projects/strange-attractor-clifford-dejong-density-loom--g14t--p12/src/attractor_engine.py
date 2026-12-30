"""2D Strange Attractors (Clifford, Peter de Jong, Gumowski-Mira) with log-density histogram and Lyapunov exponent (V2)."""

import math
from typing import Tuple
import numpy as np


def step_map(kind: str, x: float, y: float, params: Tuple[float, float, float, float]) -> Tuple[float, float]:
    a, b, c, d = params
    if kind == "clifford":
        return math.sin(a * y) + c * math.cos(a * x), math.sin(b * x) + d * math.cos(b * y)
    if kind == "dejong":
        return math.sin(a * y) - math.cos(b * x), math.sin(c * x) - math.cos(d * y)
    if kind == "gumowski_mira":
        def f(u):
            return a * u + (2.0 * (1.0 - a) * u * u) / (1.0 + u * u)
        xn = y + b * (1.0 - c * y * y) * y + f(x)
        yn = -x + f(xn)
        return xn, yn
    raise ValueError(f"Unknown attractor kind: {kind}")


def iterate_attractor(kind: str, params: Tuple[float, float, float, float], steps: int = 50000, burn_in: int = 200) -> Tuple[np.ndarray, np.ndarray]:
    x, y = 0.1, 0.1
    for _ in range(burn_in):
        x, y = step_map(kind, x, y, params)
        if not (math.isfinite(x) and math.isfinite(y)) or abs(x) > 1e6 or abs(y) > 1e6:
            return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
    xs = np.empty(steps, dtype=np.float64)
    ys = np.empty(steps, dtype=np.float64)
    count = 0
    for i in range(steps):
        x, y = step_map(kind, x, y, params)
        if not (math.isfinite(x) and math.isfinite(y)) or abs(x) > 1e6 or abs(y) > 1e6:
            break
        xs[count] = x
        ys[count] = y
        count += 1
    return xs[:count], ys[:count]


def log_density_histogram(xs: np.ndarray, ys: np.ndarray, bins: int = 256) -> np.ndarray:
    mask = np.isfinite(xs) & np.isfinite(ys)
    xs, ys = xs[mask], ys[mask]
    if xs.size == 0:
        return np.zeros((bins, bins), dtype=np.float64)
    hist, _, _ = np.histogram2d(xs, ys, bins=bins)
    mx = float(np.max(hist))
    if mx <= 0:
        return np.zeros((bins, bins), dtype=np.float64)
    return np.log1p(hist) / math.log1p(mx)


def estimate_lyapunov(kind: str, params: Tuple[float, float, float, float], steps: int = 4000, burn_in: int = 200) -> float:
    x, y = 0.1, 0.1
    for _ in range(burn_in):
        x, y = step_map(kind, x, y, params)
        if not (math.isfinite(x) and math.isfinite(y)):
            return float("nan")
    eps = 1e-7
    x2, y2 = x + eps, y
    s = 0.0
    valid = 0
    for _ in range(steps):
        x, y = step_map(kind, x, y, params)
        x2, y2 = step_map(kind, x2, y2, params)
        dx, dy = x2 - x, y2 - y
        dist = math.hypot(dx, dy)
        if dist > 1e-15 and math.isfinite(dist):
            s += math.log(dist / eps)
            valid += 1
            x2 = x + eps * (dx / dist)
            y2 = y + eps * (dy / dist)
    return s / max(valid, 1)
