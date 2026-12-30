"""Affine Iterated Function System (IFS) Chaos Game & Box-Counting Fractal Dimension Estimator."""
from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np

# Each affine map: (a, b, c, d, e, f, prob) => x' = ax + by + e, y' = cx + dy + f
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


def sample_ifs_chaos_game(preset: str, n_points: int = 20000, burn_in: int = 50, seed: int = 0) -> np.ndarray:
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset}")
    maps = PRESETS[preset]
    probs = np.array([m[6] for m in maps], dtype=float)
    probs /= np.sum(probs)
    cdf = np.cumsum(probs)
    rng = np.random.default_rng(seed)
    us = rng.random(n_points + burn_in)
    choices = np.searchsorted(cdf, us)
    pts = np.empty((n_points, 2), dtype=float)
    x, y = 0.0, 0.0
    for i, idx in enumerate(choices):
        a, b, c, d, e, f, _ = maps[int(idx)]
        x, y = a * x + b * y + e, c * x + d * y + f
        if i >= burn_in:
            pts[i - burn_in, 0] = x
            pts[i - burn_in, 1] = y
    return pts


def estimate_box_counting_dimension(pts: np.ndarray, grids: Tuple[int, ...] = (16, 32, 64, 128)) -> float:
    """Estimate Minkowski-Bouligand box-counting dimension via log(N(eps)) vs log(1/eps) OLS."""
    xmin, ymin = np.min(pts, axis=0)
    xmax, ymax = np.max(pts, axis=0)
    span = max(float(xmax - xmin), float(ymax - ymin), 1e-9)
    nx = (pts[:, 0] - xmin) / span
    ny = (pts[:, 1] - ymin) / span
    counts = []
    for g in grids:
        ix = np.clip((nx * g).astype(int), 0, g - 1)
        iy = np.clip((ny * g).astype(int), 0, g - 1)
        counts.append(len(np.unique(ix * g + iy)))
    slope, _ = np.polyfit(np.log(np.asarray(grids, dtype=float)), np.log(np.asarray(counts, dtype=float)), 1)
    return float(slope)
