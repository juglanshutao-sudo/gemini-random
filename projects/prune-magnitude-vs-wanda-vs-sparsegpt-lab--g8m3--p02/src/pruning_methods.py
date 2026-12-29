"""Post-training LLM linear-layer pruning: Magnitude vs Wanda vs SparseGPT (50% & 2:4)."""
from __future__ import annotations

import numpy as np
from scipy.linalg import cholesky


def _build_mask_from_scores(scores: np.ndarray, sparsity: float, mode: str) -> np.ndarray:
    """Return boolean keep-mask (True=keep, False=prune) for unstructured or 2:4 sparsity."""
    if not (0.0 <= sparsity <= 1.0):
        raise ValueError(f"sparsity must be in [0, 1], got {sparsity}")
    d_out, d_in = scores.shape
    if mode == "unstructured":
        k_prune = int(round(d_in * sparsity))
        if k_prune <= 0:
            return np.ones_like(scores, dtype=bool)
        if k_prune >= d_in:
            return np.zeros_like(scores, dtype=bool)
        mask = np.ones((d_out, d_in), dtype=bool)
        order = np.argsort(scores, axis=1)
        rows = np.arange(d_out)[:, None]
        mask[rows, order[:, :k_prune]] = False
        return mask
    elif mode == "2:4":
        if abs(sparsity - 0.5) > 1e-9:
            raise ValueError(f"2:4 semi-structured sparsity is fixed at 0.5, got {sparsity}")
        if d_in % 4 != 0:
            raise ValueError(f"2:4 sparsity requires d_in divisible by 4, got {d_in}")
        reshaped = scores.reshape(d_out, d_in // 4, 4)
        order = np.argsort(reshaped, axis=2)
        mask = np.ones_like(reshaped, dtype=bool)
        rows = np.arange(d_out)[:, None, None]
        grps = np.arange(d_in // 4)[None, :, None]
        mask[rows, grps, order[:, :, :2]] = False
        return mask.reshape(d_out, d_in)
    else:
        raise ValueError(f"Unknown pruning mode: {mode}")


def prune_magnitude(W: np.ndarray, sparsity: float = 0.5, mode: str = "unstructured") -> np.ndarray:
    mask = _build_mask_from_scores(np.abs(W), sparsity=sparsity, mode=mode)
    return W * mask


def prune_wanda(W: np.ndarray, X_cal: np.ndarray, sparsity: float = 0.5, mode: str = "unstructured") -> np.ndarray:
    act_norm = np.linalg.norm(X_cal, axis=0)
    scores = np.abs(W) * act_norm[None, :]
    mask = _build_mask_from_scores(scores, sparsity=sparsity, mode=mode)
    return W * mask


def prune_sparsegpt(
    W: np.ndarray,
    X_cal: np.ndarray,
    sparsity: float = 0.5,
    mode: str = "unstructured",
    block_size: int = 32,
    damp_pct: float = 0.01,
) -> np.ndarray:
    """SparseGPT (Frantar & Alistarh, 2023): block-wise OBS pruning with Hessian compensation."""
    if block_size < 1:
        raise ValueError("block_size must be >= 1")
    if not (0.0 <= sparsity <= 1.0):
        raise ValueError(f"sparsity must be in [0, 1], got {sparsity}")
    d_out, d_in = W.shape
    if mode == "2:4":
        if abs(sparsity - 0.5) > 1e-9:
            raise ValueError(f"2:4 semi-structured sparsity is fixed at 0.5, got {sparsity}")
        if d_in % 4 != 0:
            raise ValueError(f"2:4 sparsity requires d_in divisible by 4, got {d_in}")

    n_cal = X_cal.shape[0]
    H = (2.0 / max(n_cal, 1)) * (X_cal.T @ X_cal)
    dead = np.diag(H) == 0
    if np.any(dead):
        H[dead, dead] = 1.0
    # Guarantee positive definiteness even for rank-deficient calibration sets
    eff_damp_pct = max(damp_pct, 1e-4)
    damp = eff_damp_pct * max(float(np.mean(np.diag(H))), 1e-6)
    H = H + damp * np.eye(d_in)

    # Exact upper-triangular Cholesky factor of H^{-1}: R^T @ R = H^{-1}
    H_inv = np.linalg.inv(H)
    H_inv = 0.5 * (H_inv + H_inv.T)
    R = cholesky(H_inv, lower=True).T

    W_pruned = W.copy()
    for i1 in range(0, d_in, block_size):
        i2 = min(i1 + block_size, d_in)
        count = i2 - i1
        W1 = W_pruned[:, i1:i2].copy()
        R1 = R[i1:i2, i1:i2]
        Err1 = np.zeros_like(W1)

        # Conditional OBS saliency inside block: W_ij^2 / [H_{>=j}^{-1}]_jj = W_ij^2 / R_jj^2 (up to 1/2 factor)
        diag_R = np.diag(R1)
        obs_scores = (W1 ** 2) / (diag_R[None, :] ** 2 + 1e-18)
        mask1 = _build_mask_from_scores(obs_scores, sparsity=sparsity, mode=mode)

        for j in range(count):
            w = W1[:, j]
            d = R1[j, j]
            q = np.where(mask1[:, j], w, 0.0)
            err = (w - q) / d
            W1[:, j] = q
            Err1[:, j] = err
            if j + 1 < count:
                W1[:, j + 1 :] -= np.outer(err, R1[j, j + 1 :])

        W_pruned[:, i1:i2] = W1
        if i2 < d_in:
            W_pruned[:, i2:] -= Err1 @ R[i1:i2, i2:]

    return W_pruned


def generate_layer_problem(
    regime: str,
    n_cal: int = 1024,
    n_eval: int = 512,
    d_in: int = 256,
    d_out: int = 128,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((d_out, d_in)) / np.sqrt(d_in)

    def sample_X(n: int) -> np.ndarray:
        if regime == "isotropic":
            return rng.standard_normal((n, d_in))
        elif regime == "outlier_channels":
            X = rng.standard_normal((n, d_in))
            n_out = max(1, d_in // 20)
            out_idx = np.arange(0, d_in, d_in // n_out)[:n_out]
            X[:, out_idx] *= 10.0
            return X
        elif regime == "correlated_outliers":
            rho = 0.85
            Z = rng.standard_normal((n, d_in))
            X = np.empty_like(Z)
            X[:, 0] = Z[:, 0]
            scale = np.sqrt(1.0 - rho * rho)
            for j in range(1, d_in):
                X[:, j] = rho * X[:, j - 1] + scale * Z[:, j]
            n_out = max(1, d_in // 20)
            out_idx = np.arange(0, d_in, d_in // n_out)[:n_out]
            X[:, out_idx] *= 10.0
            return X
        else:
            raise ValueError(f"Unknown regime: {regime}")

    return W, sample_X(n_cal), sample_X(n_eval)


def evaluate_pruned(W: np.ndarray, W_hat: np.ndarray, X_eval: np.ndarray) -> dict[str, float]:
    Y_ref = X_eval @ W.T
    Y_hat = X_eval @ W_hat.T
    diff = Y_ref - Y_hat
    mse = float(np.mean(diff * diff))
    cos = float(np.sum(Y_ref * Y_hat) / max(float(np.linalg.norm(Y_ref)) * float(np.linalg.norm(Y_hat)), 1e-15))
    return {"mse": mse, "cosine": cos, "sparsity": float(np.mean(W_hat == 0.0))}
