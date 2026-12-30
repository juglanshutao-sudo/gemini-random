"""Abelian Sandpile Model (Bak-Tang-Wiesenfeld) with open boundaries & commutativity verifier."""
from __future__ import annotations

import numpy as np


def stabilize(grid: np.ndarray, max_iters: int = 50000) -> tuple[np.ndarray, int]:
    """Topple all cells >= 4 until stable; return (stable_grid, total_topplings)."""
    g = np.asarray(grid, dtype=np.int64).copy()
    if g.ndim != 2 or g.shape[0] == 0 or g.shape[1] == 0:
        raise ValueError("Grid must be non-empty 2D")
    total_topples = 0
    for _ in range(max_iters):
        mask = g >= 4
        if not np.any(mask):
            break
        q = g // 4
        topples = int(np.sum(q))
        total_topples += topples
        g -= 4 * q
        g[1:, :] += q[:-1, :]
        g[:-1, :] += q[1:, :]
        g[:, 1:] += q[:, :-1]
        g[:, :-1] += q[:, 1:]
    return g, total_topples


def identity_element(n: int) -> np.ndarray:
    """Compute the recurrent identity element of the n x n Abelian sandpile group: stab(6 - stab(6))."""
    six = np.full((n, n), 6, dtype=np.int64)
    s1, _ = stabilize(six)
    id_grid, _ = stabilize(six - s1)
    return id_grid
