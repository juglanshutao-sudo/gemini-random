"""Non-Negative Matrix Factorization Solvers: MU, HALS, PGD, and Truncated SVD baseline."""
from __future__ import annotations

import time
from typing import Dict, Tuple
import numpy as np


def hoyer_sparsity(M: np.ndarray) -> float:
    """Mean column-wise Hoyer sparsity in [0, 1] (1 = maximally sparse)."""
    M = np.abs(np.asarray(M, dtype=np.float64))
    n = M.shape[0]
    if n <= 1:
        return 0.0
    sqrt_n = np.sqrt(n)
    l1 = np.sum(M, axis=0)
    l2 = np.linalg.norm(M, axis=0)
    valid = l2 > 1e-15
    if not np.any(valid):
        return 0.0
    scores = (sqrt_n - (l1[valid] / l2[valid])) / (sqrt_n - 1.0)
    return float(np.mean(np.clip(scores, 0.0, 1.0)))


def _init_wh(X: np.ndarray, rank: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    m, n = X.shape
    scale = np.sqrt(max(float(np.mean(X)), 1e-12) / max(rank, 1))
    W = rng.uniform(0.1, 1.0, size=(m, rank)) * scale
    H = rng.uniform(0.1, 1.0, size=(rank, n)) * scale
    return W, H


def nmf_mu(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0) -> Dict:
    """Lee & Seung Multiplicative Updates for Frobenius NMF."""
    X = np.asarray(X, dtype=np.float64)
    if np.any(X < 0):
        raise ValueError("NMF requires non-negative matrix X")
    W, H = _init_wh(X, rank, seed)
    eps = 1e-12
    x_norm = float(np.linalg.norm(X, "fro")) + eps
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        H *= (W.T @ X) / (W.T @ W @ H + eps)
        W *= (X @ H.T) / (W @ (H @ H.T) + eps)
        if it in (1, 5, 10, 20, 40, 80, max_iter):
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    elapsed = (time.perf_counter() - t0) * 1000.0
    rel_err = float(np.linalg.norm(X - W @ H, "fro")) / x_norm
    return {"W": W, "H": H, "rel_err": rel_err, "sparsity_w": hoyer_sparsity(W), "runtime_ms": elapsed, "trace": trace}


def nmf_hals(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0) -> Dict:
    """Hierarchical Alternating Least Squares (Cichocki & Phan 2009)."""
    X = np.asarray(X, dtype=np.float64)
    if np.any(X < 0):
        raise ValueError("NMF requires non-negative matrix X")
    W, H = _init_wh(X, rank, seed)
    eps = 1e-12
    x_norm = float(np.linalg.norm(X, "fro")) + eps
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        # Update H rows
        WtX = W.T @ X
        WtW = W.T @ W
        for k in range(rank):
            denom = WtW[k, k] + eps
            H[k, :] = np.maximum(0.0, H[k, :] + (WtX[k, :] - WtW[k, :] @ H) / denom)
        # Update W cols
        XHt = X @ H.T
        HHt = H @ H.T
        for k in range(rank):
            denom = HHt[k, k] + eps
            W[:, k] = np.maximum(0.0, W[:, k] + (XHt[:, k] - W @ HHt[:, k]) / denom)
        if it in (1, 5, 10, 20, 40, 80, max_iter):
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    elapsed = (time.perf_counter() - t0) * 1000.0
    rel_err = float(np.linalg.norm(X - W @ H, "fro")) / x_norm
    return {"W": W, "H": H, "rel_err": rel_err, "sparsity_w": hoyer_sparsity(W), "runtime_ms": elapsed, "trace": trace}


def nmf_pgd(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0) -> Dict:
    """Alternating Projected Gradient Descent (Lipschitz step size)."""
    X = np.asarray(X, dtype=np.float64)
    if np.any(X < 0):
        raise ValueError("NMF requires non-negative matrix X")
    W, H = _init_wh(X, rank, seed)
    eps = 1e-12
    x_norm = float(np.linalg.norm(X, "fro")) + eps
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        WtW = W.T @ W
        L_h = float(np.linalg.norm(WtW, 2)) + eps
        grad_h = WtW @ H - W.T @ X
        H = np.maximum(0.0, H - grad_h / L_h)

        HHt = H @ H.T
        L_w = float(np.linalg.norm(HHt, 2)) + eps
        grad_w = W @ HHt - X @ H.T
        W = np.maximum(0.0, W - grad_w / L_w)

        if it in (1, 5, 10, 20, 40, 80, max_iter):
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    elapsed = (time.perf_counter() - t0) * 1000.0
    rel_err = float(np.linalg.norm(X - W @ H, "fro")) / x_norm
    return {"W": W, "H": H, "rel_err": rel_err, "sparsity_w": hoyer_sparsity(W), "runtime_ms": elapsed, "trace": trace}


def truncated_svd_baseline(X: np.ndarray, rank: int) -> Dict:
    """Unconstrained rank-k SVD lower bound (Eckart-Young)."""
    X = np.asarray(X, dtype=np.float64)
    eps = 1e-12
    x_norm = float(np.linalg.norm(X, "fro")) + eps
    t0 = time.perf_counter()
    U, s, Vt = np.linalg.svd(X, full_matrices=False)
    W = U[:, :rank] * np.sqrt(s[:rank])
    H = (np.sqrt(s[:rank])[:, None]) * Vt[:rank, :]
    elapsed = (time.perf_counter() - t0) * 1000.0
    rel_err = float(np.linalg.norm(X - W @ H, "fro")) / x_norm
    return {"W": W, "H": H, "rel_err": rel_err, "sparsity_w": hoyer_sparsity(W), "runtime_ms": elapsed}
