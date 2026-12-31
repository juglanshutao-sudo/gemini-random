import math
import numpy as np

PRESETS = {
    "fern": [
        (0.01, 0.00, 0.00, 0.00, 0.16, 0.00, 0.00),
        (0.85, 0.85, 0.04, -0.04, 0.85, 0.00, 1.60),
        (0.07, 0.20, -0.26, 0.23, 0.22, 0.00, 1.60),
        (0.07, -0.15, 0.28, 0.26, 0.24, 0.00, 0.44),
    ],
    "sierpinski": [
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0),
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.5, 0.0),
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.25, 0.4330127),
    ],
    "dragon": [
        (0.5, 0.5, -0.5, 0.5, 0.5, 0.0, 0.0),
        (0.5, -0.5, -0.5, 0.5, -0.5, 1.0, 0.0),
    ],
}


def sample_ifs(preset="fern", n_points=10000, burn_in=20, seed=0):
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset}")
    if isinstance(n_points, bool) or not isinstance(n_points, int) or n_points < 1:
        raise ValueError("n_points must be integer >= 1")
    if isinstance(burn_in, bool) or not isinstance(burn_in, int) or burn_in < 0:
        raise ValueError("burn_in must be integer >= 0")
    rules = PRESETS[preset]
    probs = np.array([r[0] for r in rules], dtype=np.float64)
    probs /= np.sum(probs)
    cdf = np.cumsum(probs)
    rng = np.random.default_rng(seed)
    us = rng.random(n_points + burn_in)
    idxs = np.searchsorted(cdf, us)
    x, y = 0.0, 0.0
    out = np.empty((n_points, 2), dtype=np.float64)
    for t, idx in enumerate(idxs):
        _, a, b, c, d, e, f = rules[int(idx)]
        nx = a * x + b * y + e
        ny = c * x + d * y + f
        x, y = nx, ny
        if t >= burn_in:
            out[t - burn_in] = (x, y)
    return out
