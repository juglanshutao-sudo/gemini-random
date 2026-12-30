"""Max-Cut exact & approximation solvers: Exact, Goemans-Williamson SDP (Burer-Monteiro), Greedy, 1-Flip LS."""

from __future__ import annotations

import numpy as np


def generate_graph(n: int, regime: str = "er", seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    W = np.zeros((n, n), dtype=np.float64)
    if regime == "er":
        p = 0.35
        mask = rng.random((n, n)) < p
        mask = np.triu(mask, 1)
        W[mask] = 1.0
        W = W + W.T
    elif regime == "weighted_er":
        p = 0.4
        mask = np.triu(rng.random((n, n)) < p, 1)
        W[mask] = rng.uniform(0.5, 5.0, size=int(mask.sum()))
        W = W + W.T
    elif regime == "bipartite_noisy":
        # Planted bipartite + 15% intra-part noise edges
        mid = n // 2
        for i in range(mid):
            for j in range(mid, n):
                if rng.random() < 0.65:
                    W[i, j] = W[j, i] = 1.0
        for i in range(n):
            for j in range(i + 1, n):
                if (i < mid) == (j < mid) and rng.random() < 0.12:
                    W[i, j] = W[j, i] = 1.0
    else:
        raise ValueError(f"Unknown regime: {regime}")
    return W


def cut_value(W: np.ndarray, x: np.ndarray) -> float:
    """Cut weight for spin vector x in {-1, +1}^n: 0.25 * sum W_ij (1 - x_i x_j)."""
    x = np.asarray(x, dtype=np.float64)
    return float(0.25 * (np.sum(W) - x @ (W @ x)))


def maxcut_exact(W: np.ndarray) -> tuple[float, np.ndarray]:
    n = W.shape[0]
    if n > 20:
        raise ValueError("Exact Max-Cut limited to n <= 20")
    if n <= 1:
        return 0.0, np.ones(n, dtype=np.int8)
    best_val = -1.0
    best_x = np.ones(n, dtype=np.int8)
    # Fix x[0] = +1 by symmetry
    for mask in range(1 << (n - 1)):
        x = np.ones(n, dtype=np.int8)
        for i in range(n - 1):
            if (mask >> i) & 1:
                x[i + 1] = -1
        val = cut_value(W, x)
        if val > best_val:
            best_val = val
            best_x = x
    return best_val, best_x


def maxcut_greedy(W: np.ndarray) -> tuple[float, np.ndarray]:
    """Sahni-Gonzalez deterministic 0.5-approximation greedy Max-Cut."""
    n = W.shape[0]
    x = np.zeros(n, dtype=np.int8)
    for i in range(n):
        w_pos = float(np.sum(W[i, :i][x[:i] == 1]))
        w_neg = float(np.sum(W[i, :i][x[:i] == -1]))
        x[i] = -1 if w_pos >= w_neg else 1
    return cut_value(W, x), x


def maxcut_local_search(W: np.ndarray, seed: int = 0, restarts: int = 1) -> tuple[float, np.ndarray]:
    """1-flip local search (0.5-approx worst-case, strong in practice)."""
    rng = np.random.default_rng(seed)
    n = W.shape[0]
    best_val = -1.0
    best_x = np.ones(n, dtype=np.int8)
    for _ in range(restarts):
        x = rng.choice(np.array([-1, 1], dtype=np.int8), size=n)
        improved = True
        while improved:
            improved = False
            # Gain of flipping x[i] is x[i] * (W[i] @ x)
            wx = W @ x
            gains = x * wx
            idx = int(np.argmax(gains))
            if gains[idx] > 1e-12:
                x[idx] = -x[idx]
                improved = True
        val = cut_value(W, x)
        if val > best_val:
            best_val = val
            best_x = x.copy()
    return best_val, best_x


def maxcut_gw_sdp(
    W: np.ndarray,
    rank: int | None = None,
    iters: int = 180,
    n_rounds: int = 32,
    seed: int = 0,
) -> tuple[float, np.ndarray]:
    """Goemans-Williamson SDP solved via Burer-Monteiro manifold gradient ascent + hyperplane rounding."""
    rng = np.random.default_rng(seed)
    n = W.shape[0]
    if n <= 1:
        return 0.0, np.ones(n, dtype=np.int8)
    r = rank if rank is not None else min(n, max(4, int(np.ceil(np.sqrt(2 * n))) + 2))
    V = rng.normal(size=(n, r))
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)

    # Objective: maximize -0.25 * trace(V^T W V) subject to ||V_i||_2 = 1
    # Projected gradient ascent on oblique manifold with Barzilai-Borwein-like step
    row_max = float(np.max(np.sum(np.abs(W), axis=1)))
    lr = 1.0 / max(row_max, 1.0)
    for _ in range(iters):
        grad = -(W @ V)
        # Project onto tangent space of unit spheres
        dots = np.sum(grad * V, axis=1, keepdims=True)
        tgrad = grad - dots * V
        V = V + lr * tgrad
        V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)

    best_val = -1.0
    best_x = np.ones(n, dtype=np.int8)
    for _ in range(n_rounds):
        g = rng.normal(size=r)
        x = np.where((V @ g) >= 0.0, 1, -1).astype(np.int8)
        val = cut_value(W, x)
        if val > best_val:
            best_val = val
            best_x = x
    return best_val, best_x
