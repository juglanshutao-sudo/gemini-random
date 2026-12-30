"""Non-Negative Matrix Factorization Solvers (V2 Hardened): MU, HALS, PGD, SVD."""
from __future__ import annotations

import time
from typing import Dict, Tuple
import numpy as np


def _validate_nmf(X: np.ndarray, rank: int) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2:
        raise ValueError("X must be 2D")
    if not np.all(np.isfinite(X)):
        raise ValueError("X must be finite")
    if np.any(X < 0):
        raise ValueError("NMF requires non-negative matrix X")
    if rank <= 0 or rank > min(X.shape):
        raise ValueError(f"rank must be in [1, {min(X.shape)}]")
    return X


def hoyer_sparsity(M: np.ndarray) -> float:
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


def _init_wh(X: np.ndarray, rank: int, seed: int, init: str = "random") -> Tuple[np.ndarray, np.ndarray]:
    if init == "nndsvda":
        U, s, Vt = np.linalg.svd(X, full_matrices=False)
        W = np.zeros((X.shape[0], rank), dtype=np.float64)
        H = np.zeros((rank, X.shape[1]), dtype=np.float64)
        W[:, 0] = np.sqrt(s[0]) * np.abs(U[:, 0])
        H[0, :] = np.sqrt(s[0]) * np.abs(Vt[0, :])
        for j in range(1, rank):
            x, y = U[:, j], Vt[j, :]
            xp, xn = np.maximum(x, 0.0), np.maximum(-x, 0.0)
            yp, yn = np.maximum(y, 0.0), np.maximum(-y, 0.0)
            mp = np.linalg.norm(xp) * np.linalg.norm(yp)
            mn = np.linalg.norm(xn) * np.linalg.norm(yn)
            if mp >= mn and mp > 1e-15:
                u, v, sigma = xp / np.linalg.norm(xp), yp / np.linalg.norm(yp), mp
            elif mn > 1e-15:
                u, v, sigma = xn / np.linalg.norm(xn), yn / np.linalg.norm(yn), mn
            else:
                u, v, sigma = np.zeros_like(x), np.zeros_like(y), 0.0
            W[:, j] = np.sqrt(s[j] * sigma) * u
            H[j, :] = np.sqrt(s[j] * sigma) * v
        avg = max(float(np.mean(X)), 1e-12)
        W[W == 0] = avg * 0.01
        H[H == 0] = avg * 0.01
        return W, H
    rng = np.random.default_rng(seed)
    m, n = X.shape
    scale = np.sqrt(max(float(np.mean(X)), 1e-12) / max(rank, 1))
    return rng.uniform(0.1, 1.0, size=(m, rank)) * scale, rng.uniform(0.1, 1.0, size=(rank, n)) * scale


def _zero_result(X: np.ndarray, rank: int) -> Dict:
    return {
        "W": np.zeros((X.shape[0], rank)), "H": np.zeros((rank, X.shape[1])),
        "rel_err": 0.0, "sparsity_w": 0.0, "runtime_ms": 0.0, "trace": [(0, 0.0, 0.0)],
    }


def nmf_mu(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0, init: str = "random") -> Dict:
    X = _validate_nmf(X, rank)
    x_norm = float(np.linalg.norm(X, "fro"))
    if x_norm <= 1e-15:
        return _zero_result(X, rank)
    W, H = _init_wh(X, rank, seed, init)
    eps = 1e-12
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        H = np.maximum(1e-16, H * (W.T @ X) / (W.T @ W @ H + eps))
        W = np.maximum(1e-16, W * (X @ H.T) / (W @ (H @ H.T) + eps))
        if it in (1, 5, 10, 20, 40, 80, max_iter) or it % 25 == 0:
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    return {"W": W, "H": H, "rel_err": float(np.linalg.norm(X - W @ H, "fro")) / x_norm,
            "sparsity_w": hoyer_sparsity(W), "runtime_ms": (time.perf_counter() - t0) * 1000.0, "trace": trace}


def nmf_hals(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0, init: str = "random") -> Dict:
    X = _validate_nmf(X, rank)
    x_norm = float(np.linalg.norm(X, "fro"))
    if x_norm <= 1e-15:
        return _zero_result(X, rank)
    W, H = _init_wh(X, rank, seed, init)
    eps = 1e-12
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        WtX, WtW = W.T @ X, W.T @ W
        for k in range(rank):
            H[k, :] = np.maximum(0.0, H[k, :] + (WtX[k, :] - WtW[k, :] @ H) / (WtW[k, k] + eps))
        XHt, HHt = X @ H.T, H @ H.T
        for k in range(rank):
            W[:, k] = np.maximum(0.0, W[:, k] + (XHt[:, k] - W @ HHt[:, k]) / (HHt[k, k] + eps))
        if it in (1, 5, 10, 20, 40, 80, max_iter) or it % 25 == 0:
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    return {"W": W, "H": H, "rel_err": float(np.linalg.norm(X - W @ H, "fro")) / x_norm,
            "sparsity_w": hoyer_sparsity(W), "runtime_ms": (time.perf_counter() - t0) * 1000.0, "trace": trace}


def nmf_pgd(X: np.ndarray, rank: int, max_iter: int = 120, seed: int = 0, init: str = "random") -> Dict:
    X = _validate_nmf(X, rank)
    x_norm = float(np.linalg.norm(X, "fro"))
    if x_norm <= 1e-15:
        return _zero_result(X, rank)
    W, H = _init_wh(X, rank, seed, init)
    eps = 1e-12
    t0 = time.perf_counter()
    trace = []
    for it in range(1, max_iter + 1):
        WtW, WtX = W.T @ W, W.T @ X
        L_h = float(np.linalg.norm(WtW, 2)) + eps
        # 3 inner FISTA-accelerated projected gradient steps for fair subproblem parity
        Y, t_k = H.copy(), 1.0
        for _ in range(3):
            H_new = np.maximum(0.0, Y - (WtW @ Y - WtX) / L_h)
            t_new = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t_k * t_k))
            Y = H_new + ((t_k - 1.0) / t_new) * (H_new - H)
            H, t_k = H_new, t_new

        HHt, XHt = H @ H.T, X @ H.T
        L_w = float(np.linalg.norm(HHt, 2)) + eps
        Yw, t_w = W.copy(), 1.0
        for _ in range(3):
            W_new = np.maximum(0.0, Yw - (Yw @ HHt - XHt) / L_w)
            t_new = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t_w * t_w))
            Yw = W_new + ((t_w - 1.0) / t_new) * (W_new - W)
            W, t_w = W_new, t_new

        if it in (1, 5, 10, 20, 40, 80, max_iter) or it % 25 == 0:
            trace.append((it, (time.perf_counter() - t0) * 1000.0, float(np.linalg.norm(X - W @ H, "fro")) / x_norm))
    return {"W": W, "H": H, "rel_err": float(np.linalg.norm(X - W @ H, "fro")) / x_norm,
            "sparsity_w": hoyer_sparsity(W), "runtime_ms": (time.perf_counter() - t0) * 1000.0, "trace": trace}


def truncated_svd_baseline(X: np.ndarray, rank: int) -> Dict:
    X = _validate_nmf(X, rank)
    x_norm = float(np.linalg.norm(X, "fro"))
    if x_norm <= 1e-15:
        return _zero_result(X, rank)
    t0 = time.perf_counter()
    U, s, Vt = np.linalg.svd(X, full_matrices=False)
    W = U[:, :rank] * np.sqrt(s[:rank])
    H = (np.sqrt(s[:rank])[:, None]) * Vt[:rank, :]
    return {"W": W, "H": H, "rel_err": float(np.linalg.norm(X - W @ H, "fro")) / x_norm,
            "sparsity_w": hoyer_sparsity(W), "runtime_ms": (time.perf_counter() - t0) * 1000.0}
