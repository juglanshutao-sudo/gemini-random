"""Abelian Sandpile Model (V2 — negative-grain guard & non-convergence error)."""
from __future__ import annotations

import numpy as np


def stabilize(grid: np.ndarray, max_iters: int = 50000) -> tuple[np.ndarray, int]:
    g = np.asarray(grid, dtype=np.int64).copy()
    if g.ndim != 2 or g.shape[0] == 0 or g.shape[1] == 0:
        raise ValueError("Grid must be non-empty 2D")
    if np.any(g < 0):
        raise ValueError("Sandpile grain counts must be non-negative")
    if max_iters < 0:
        raise ValueError("max_iters must be >= 0")
    total_topples = 0
    for _ in range(max_iters):
        mask = g >= 4
        if not np.any(mask):
            return g, total_topples
        q = g // 4
        total_topples += int(np.sum(q))
        g -= 4 * q
        g[1:, :] += q[:-1, :]
        g[:-1, :] += q[1:, :]
        g[:, 1:] += q[:, :-1]
        g[:, :-1] += q[:, 1:]
    if np.any(g >= 4):
        raise RuntimeError("Sandpile did not stabilize within max_iters")
    return g, total_topples


def identity_element(n: int) -> np.ndarray:
    if n <= 0:
        raise ValueError("Grid size n must be positive")
    six = np.full((n, n), 6, dtype=np.int64)
    s1, _ = stabilize(six)
    id_grid, _ = stabilize(six - s1)
    return id_grid
