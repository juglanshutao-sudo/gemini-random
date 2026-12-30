"""Iterated Function System (IFS) Chaos Game & Box-Counting Fractal Dimension Estimator (V2)."""
from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np

PRESETS: Dict[str, List[Tuple[float, float, float, float, float, float, float]]] = {
    "barnsley_fern": [
        (0.00, 0.00, 0.00, 0.16, 0.00, 0.00, 0.01),
        (0.85, 0.04, -0.04, 0.85, 0.00, 1.60, 0.85),
        (0.20, -0.26, 0.23, 0.22, 0.00, 1.60, 0.07),
        (-0.15, 0.28, 0.26, 0.24, 0.00, 0.44, 0.07),
    ],
    "sierpinski": [
        (0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 1.0 / 3.0),
        (0.5, 0.0, 0.0, 0.5, 0.5, 0.0, 1.0 / 3.0),
        (0.5, 0.0, 0.0, 0.5, 0.25, 0.4330127, 1.0 / 3.0),
    ],
    "heighway_dragon": [
        (0.5, -0.5, 0.5, 0.5, 0.0, 0.0, 0.5),
        (-0.5, -0.5, 0.5, -0.5, 1.0, 0.0, 0.5),
    ],
}


def sample_ifs(preset: str, n_points: int = 30000, burn_in: int = 100, seed: int = 42) -> np.ndarray:
    if preset not in PRESETS:
        raise ValueError(f"Unknown IFS preset: {preset}")
    if n_points <= 0 or burn_in < 0:
        raise ValueError("n_points must be positive and burn_in non-negative.")
    maps = PRESETS[preset]
    probs = np.array([m[6] for m in maps], dtype=np.float64)
    probs /= probs.sum()
    cdf = np.cumsum(probs)
    rng = np.random.default_rng(seed)
    us = rng.random(n_points + burn_in)
    x, y = 0.0, 0.0
    pts = np.empty((n_points, 2), dtype=np.float64)
    for i, u in enumerate(us):
        idx = int(np.searchsorted(cdf, u))
        if idx >= len(maps):
            idx = len(maps) - 1
        a, b, c, d, e, f, _ = maps[idx]
        x, y = a * x + b * y + e, c * x + d * y + f
        if i >= burn_in:
            pts[i - burn_in] = (x, y)
    return pts


def estimate_box_counting_dimension(pts: np.ndarray, grid_sizes=(16, 32, 64, 128)) -> float:
    if len(pts) == 0:
        raise ValueError("pts must be non-empty.")
    mins = pts.min(axis=0)
    span = np.maximum(pts.max(axis=0) - mins, 1e-12)
    norm = (pts - mins) / span
    logs_n, logs_eps = [], []
    for g in grid_sizes:
        cells = np.floor(np.clip(norm * g, 0, g - 1)).astype(np.int64)
        uniq = len(np.unique(cells[:, 0] * g + cells[:, 1]))
        logs_n.append(np.log(float(uniq)))
        logs_eps.append(np.log(float(g)))
    slope, _ = np.polyfit(logs_eps, logs_n, 1)
    return float(slope)
