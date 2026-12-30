"""Prigogine-Lefever Brusselator Hopf bifurcation & 2D Turing pattern PDE solver."""
from __future__ import annotations

import numpy as np


def hopf_threshold(a: float) -> float:
    if a <= 0:
        raise ValueError("a must be positive")
    return 1.0 + a * a


def turing_threshold(a: float, du: float, dv: float) -> float:
    if a <= 0 or du <= 0 or dv <= 0:
        raise ValueError("a, du, dv must be positive")
    return (1.0 + a * np.sqrt(du / dv)) ** 2


def simulate_brusselator_2d(n: int = 28, steps: int = 500, dt: float = 0.01, dx: float = 1.0,
                            a: float = 2.0, b: float = 4.2, du: float = 0.1, dv: float = 1.0, seed: int = 7):
    rng = np.random.default_rng(seed)
    u = np.full((n, n), a, dtype=np.float64) + rng.normal(0.0, 0.03, size=(n, n))
    v = np.full((n, n), b / a, dtype=np.float64) + rng.normal(0.0, 0.03, size=(n, n))
    inv_dx2 = 1.0 / (dx * dx)
    for _ in range(steps):
        lu = (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4.0 * u) * inv_dx2
        lv = (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1) - 4.0 * v) * inv_dx2
        u2v = u * u * v
        u = u + dt * (du * lu + a - (b + 1.0) * u + u2v)
        v = v + dt * (dv * lv + b * u - u2v)
    return u, v
