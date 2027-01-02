"""Controlled PEFT adaptation benchmark: Full-FT vs LoRA vs DoRA vs Random-Basis (V2 exact gradients)."""

from __future__ import annotations
import time
import numpy as np


def make_adaptation_task(d: int = 48, n_train: int = 240, n_test: int = 200, delta_rank: int = 4, shift_scale: float = 0.6, seed: int = 0) -> dict:
    if not (1 <= delta_rank <= d):
        raise ValueError(f"delta_rank must be in [1, {d}], got {delta_rank}")
    if shift_scale < 0.0:
        raise ValueError("shift_scale must be >= 0")
    rng = np.random.default_rng(seed)
    U0, _, Vt0 = np.linalg.svd(rng.standard_normal((d, d)), full_matrices=False)
    s0 = np.geomspace(1.5, 0.3, d)
    W0 = (U0 * s0) @ Vt0

    U_d = rng.standard_normal((d, delta_rank))
    V_d = rng.standard_normal((delta_rank, d))
    Delta_W = U_d @ V_d
    Delta_W = Delta_W / np.linalg.norm(Delta_W, "fro") * (shift_scale * np.linalg.norm(W0, "fro"))
    W_star = W0 + Delta_W

    X_train = rng.standard_normal((n_train, d)) / np.sqrt(d)
    X_test = rng.standard_normal((n_test, d)) / np.sqrt(d)
    noise = 0.02 * rng.standard_normal((n_train, d))
    Y_train = X_train @ W_star.T + noise
    Y_test = X_test @ W_star.T
    return {
        "W0": W0, "W_star": W_star, "Delta_W": Delta_W, "delta_rank": delta_rank,
        "X_train": X_train, "Y_train": Y_train, "X_test": X_test, "Y_test": Y_test,
    }


def subspace_alignment(Delta_hat: np.ndarray, Delta_true: np.ndarray, k: int) -> float:
    """Bi-subspace (left + right) Grassmann alignment in [0, 1]; returns 0.0 for zero updates."""
    if np.linalg.norm(Delta_hat, "fro") < 1e-12 or np.linalg.norm(Delta_true, "fro") < 1e-12:
        return 0.0
    U_hat, S_hat, Vt_hat = np.linalg.svd(Delta_hat, full_matrices=False)
    U_true, _, Vt_true = np.linalg.svd(Delta_true, full_matrices=False)
    eff_rank = int(np.sum(S_hat > 1e-9))
    if eff_rank == 0:
        return 0.0
    r_use = min(k, eff_rank)
    left = float(np.linalg.norm(U_hat[:, :r_use].T @ U_true[:, :k], "fro") ** 2 / k)
    right = float(np.linalg.norm(Vt_hat[:r_use, :] @ Vt_true[:k, :].T, "fro") ** 2 / k)
    return 0.5 * (left + right)


def _adam_step(param: np.ndarray, grad: np.ndarray, m: np.ndarray, v: np.ndarray, t: int, lr: float, b1: float = 0.9, b2: float = 0.999, eps: float = 1e-8):
    m[:] = b1 * m + (1.0 - b1) * grad
    v[:] = b2 * v + (1.0 - b2) * (grad * grad)
    m_hat = m / (1.0 - b1 ** t)
    v_hat = v / (1.0 - b2 ** t)
    param -= lr * m_hat / (np.sqrt(v_hat) + eps)


def train_full_ft(task: dict, steps: int = 220, lr: float = 0.03) -> dict:
    t0 = time.perf_counter()
    W = task["W0"].copy()
    X, Y = task["X_train"], task["Y_train"]
    Xt, Yt = task["X_test"], task["Y_test"]
    m, v = np.zeros_like(W), np.zeros_like(W)
    n, d = X.shape
    for t in range(1, steps + 1):
        pred = X @ W.T
        diff = (pred - Y) * (2.0 / (n * d))
        gW = diff.T @ X
        _adam_step(W, gW, m, v, t, lr)
    ms = (time.perf_counter() - t0) * 1000.0
    Delta_hat = W - task["W0"]
    return {
        "W": W,
        "test_mse": float(np.mean((Xt @ W.T - Yt) ** 2)),
        "rel_frob_err": float(np.linalg.norm(Delta_hat - task["Delta_W"], "fro") / np.linalg.norm(task["Delta_W"], "fro")),
        "params": int(W.size),
        "alignment": subspace_alignment(Delta_hat, task["Delta_W"], k=task["delta_rank"]),
        "train_ms": round(ms, 3),
    }


def train_lora(task: dict, rank: int = 4, steps: int = 220, lr: float = 0.05, seed: int = 0, freeze_A: bool = False) -> dict:
    if rank <= 0:
        raise ValueError(f"rank must be > 0, got {rank}")
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    W0 = task["W0"]
    d = W0.shape[0]
    A = rng.standard_normal((rank, d)) * (1.0 / np.sqrt(d))
    B = np.zeros((d, rank), dtype=np.float64)
    scale = 1.0 / np.sqrt(rank)
    X, Y = task["X_train"], task["Y_train"]
    Xt, Yt = task["X_test"], task["Y_test"]
    mA, vA = np.zeros_like(A), np.zeros_like(A)
    mB, vB = np.zeros_like(B), np.zeros_like(B)
    n = X.shape[0]

    for t in range(1, steps + 1):
        W = W0 + scale * (B @ A)
        pred = X @ W.T
        diff = (pred - Y) * (2.0 / (n * d))
        gW = diff.T @ X
        # Compute BOTH gradients BEFORE in-place Adam updates!
        gB = scale * (gW @ A.T)
        gA = None if freeze_A else scale * (B.T @ gW)
        _adam_step(B, gB, mB, vB, t, lr)
        if gA is not None:
            _adam_step(A, gA, mA, vA, t, lr)

    ms = (time.perf_counter() - t0) * 1000.0
    W = W0 + scale * (B @ A)
    Delta_hat = W - W0
    return {
        "W": W,
        "test_mse": float(np.mean((Xt @ W.T - Yt) ** 2)),
        "rel_frob_err": float(np.linalg.norm(Delta_hat - task["Delta_W"], "fro") / np.linalg.norm(task["Delta_W"], "fro")),
        "params": int(B.size if freeze_A else (A.size + B.size)),
        "alignment": subspace_alignment(Delta_hat, task["Delta_W"], k=task["delta_rank"]),
        "train_ms": round(ms, 3),
    }


def train_dora(task: dict, rank: int = 4, steps: int = 220, lr: float = 0.05, seed: int = 0) -> dict:
    """Weight-Decomposed Low-Rank Adaptation (DoRA) with exact chain rule and non-negative magnitude guard."""
    if rank <= 0:
        raise ValueError(f"rank must be > 0, got {rank}")
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    W0 = task["W0"]
    d = W0.shape[0]
    A = rng.standard_normal((rank, d)) * (1.0 / np.sqrt(d))
    B = np.zeros((d, rank), dtype=np.float64)
    mag = np.linalg.norm(W0, axis=1, keepdims=True)
    scale = 1.0 / np.sqrt(rank)
    X, Y = task["X_train"], task["Y_train"]
    Xt, Yt = task["X_test"], task["Y_test"]
    mA, vA = np.zeros_like(A), np.zeros_like(A)
    mB, vB = np.zeros_like(B), np.zeros_like(B)
    mm, vm = np.zeros_like(mag), np.zeros_like(mag)
    n = X.shape[0]

    for t in range(1, steps + 1):
        V = W0 + scale * (B @ A)
        V_norm = np.linalg.norm(V, axis=1, keepdims=True)
        V_hat = V / np.maximum(V_norm, 1e-12)
        W = mag * V_hat
        pred = X @ W.T
        diff = (pred - Y) * (2.0 / (n * d))
        gW = diff.T @ X

        g_mag = np.sum(gW * V_hat, axis=1, keepdims=True)
        proj = np.sum(gW * V_hat, axis=1, keepdims=True)
        gV = (mag / np.maximum(V_norm, 1e-12)) * (gW - proj * V_hat)
        gB = scale * (gV @ A.T)
        gA = scale * (B.T @ gV)

        _adam_step(mag, g_mag, mm, vm, t, lr)
        np.maximum(mag, 1e-6, out=mag)
        _adam_step(B, gB, mB, vB, t, lr)
        _adam_step(A, gA, mA, vA, t, lr)

    ms = (time.perf_counter() - t0) * 1000.0
    V = W0 + scale * (B @ A)
    W = mag * (V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12))
    Delta_hat = W - W0
    return {
        "W": W,
        "test_mse": float(np.mean((Xt @ W.T - Yt) ** 2)),
        "rel_frob_err": float(np.linalg.norm(Delta_hat - task["Delta_W"], "fro") / np.linalg.norm(task["Delta_W"], "fro")),
        "params": int(A.size + B.size + mag.size),
        "alignment": subspace_alignment(Delta_hat, task["Delta_W"], k=task["delta_rank"]),
        "train_ms": round(ms, 3),
    }
