"""Controlled parameter-efficient adaptation benchmark: Full-FT vs LoRA vs DoRA vs Random-Basis."""

from __future__ import annotations
import numpy as np


def make_adaptation_task(d: int = 48, n_train: int = 240, n_test: int = 200, delta_rank: int = 4, shift_scale: float = 0.6, seed: int = 0) -> dict:
    """Create pretrained W0 and shifted target W_star = W0 + Delta_W with controlled rank."""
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
    return {"W0": W0, "W_star": W_star, "Delta_W": Delta_W, "X_train": X_train, "Y_train": Y_train, "X_test": X_test, "Y_test": Y_test}


def subspace_alignment(Delta_hat: np.ndarray, Delta_true: np.ndarray, k: int = 4) -> float:
    """Mean squared cosine similarity between top-k left singular vectors."""
    U_hat, _, _ = np.linalg.svd(Delta_hat, full_matrices=False)
    U_true, _, _ = np.linalg.svd(Delta_true, full_matrices=False)
    k = min(k, U_hat.shape[1], U_true.shape[1])
    M = U_hat[:, :k].T @ U_true[:, :k]
    return float(np.linalg.norm(M, "fro") ** 2 / k)


def _adam_step(param: np.ndarray, grad: np.ndarray, m: np.ndarray, v: np.ndarray, t: int, lr: float, b1: float = 0.9, b2: float = 0.999, eps: float = 1e-8):
    m[:] = b1 * m + (1.0 - b1) * grad
    v[:] = b2 * v + (1.0 - b2) * (grad * grad)
    m_hat = m / (1.0 - b1 ** t)
    v_hat = v / (1.0 - b2 ** t)
    param -= lr * m_hat / (np.sqrt(v_hat) + eps)


def train_full_ft(task: dict, steps: int = 220, lr: float = 0.05) -> dict:
    W = task["W0"].copy()
    X, Y = task["X_train"], task["Y_train"]
    Xt, Yt = task["X_test"], task["Y_test"]
    m, v = np.zeros_like(W), np.zeros_like(W)
    n = X.shape[0]
    for t in range(1, steps + 1):
        pred = X @ W.T
        diff = (pred - Y) * (2.0 / (n * W.shape[0]))
        gW = diff.T @ X
        _adam_step(W, gW, m, v, t, lr)
    test_mse = float(np.mean((Xt @ W.T - Yt) ** 2))
    train_mse = float(np.mean((X @ W.T - Y) ** 2))
    return {
        "W": W,
        "train_mse": train_mse,
        "test_mse": test_mse,
        "params": int(W.size),
        "alignment": subspace_alignment(W - task["W0"], task["Delta_W"]),
    }


def train_lora(task: dict, rank: int = 4, steps: int = 220, lr: float = 0.05, seed: int = 0, freeze_A: bool = False) -> dict:
    rng = np.random.default_rng(seed)
    W0 = task["W0"]
    d = W0.shape[0]
    A = rng.standard_normal((rank, d)) * (1.0 / np.sqrt(d))
    B = np.zeros((d, rank), dtype=np.float64)
    scale = 2.0 / rank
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
        gB = scale * (gW @ A.T)
        _adam_step(B, gB, mB, vB, t, lr)
        if not freeze_A:
            gA = scale * (B.T @ gW)
            _adam_step(A, gA, mA, vA, t, lr)

    W = W0 + scale * (B @ A)
    test_mse = float(np.mean((Xt @ W.T - Yt) ** 2))
    train_mse = float(np.mean((X @ W.T - Y) ** 2))
    params = int(B.size if freeze_A else (A.size + B.size))
    return {
        "W": W,
        "train_mse": train_mse,
        "test_mse": test_mse,
        "params": params,
        "alignment": subspace_alignment(W - W0, task["Delta_W"]),
    }


def train_dora(task: dict, rank: int = 4, steps: int = 220, lr: float = 0.05, seed: int = 0) -> dict:
    """Weight-Decomposed Low-Rank Adaptation (DoRA): W = m * (W0 + s*B@A) / ||W0 + s*B@A||_row."""
    rng = np.random.default_rng(seed)
    W0 = task["W0"]
    d = W0.shape[0]
    A = rng.standard_normal((rank, d)) * (1.0 / np.sqrt(d))
    B = np.zeros((d, rank), dtype=np.float64)
    mag = np.linalg.norm(W0, axis=1, keepdims=True)  # (d, 1)
    scale = 2.0 / rank
    X, Y = task["X_train"], task["Y_train"]
    Xt, Yt = task["X_test"], task["Y_test"]
    mA, vA = np.zeros_like(A), np.zeros_like(A)
    mB, vB = np.zeros_like(B), np.zeros_like(B)
    mm, vm = np.zeros_like(mag), np.zeros_like(mag)
    n = X.shape[0]

    for t in range(1, steps + 1):
        V = W0 + scale * (B @ A)
        V_norm = np.linalg.norm(V, axis=1, keepdims=True) + 1e-8
        V_hat = V / V_norm
        W = mag * V_hat
        pred = X @ W.T
        diff = (pred - Y) * (2.0 / (n * d))
        gW = diff.T @ X

        g_mag = np.sum(gW * V_hat, axis=1, keepdims=True)
        # Exact chain rule through row normalization V / ||V||_2
        proj = np.sum(gW * V_hat, axis=1, keepdims=True)
        gV = (mag / V_norm) * (gW - proj * V_hat)
        gB = scale * (gV @ A.T)
        gA = scale * (B.T @ gV)

        _adam_step(mag, g_mag, mm, vm, t, lr)
        _adam_step(B, gB, mB, vB, t, lr)
        _adam_step(A, gA, mA, vA, t, lr)

    V = W0 + scale * (B @ A)
    W = mag * (V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-8))
    test_mse = float(np.mean((Xt @ W.T - Yt) ** 2))
    train_mse = float(np.mean((X @ W.T - Y) ** 2))
    params = int(A.size + B.size + mag.size)
    return {
        "W": W,
        "train_mse": train_mse,
        "test_mse": test_mse,
        "params": params,
        "alignment": subspace_alignment(W - W0, task["Delta_W"]),
    }
