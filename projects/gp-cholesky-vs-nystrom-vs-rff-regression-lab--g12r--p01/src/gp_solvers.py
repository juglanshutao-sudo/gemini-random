"""Gaussian Process Regression Scaling: Exact Cholesky, Nystrom, RFF, Local KNN."""
from __future__ import annotations

import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist


def _validate_xy(
    X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    X_tr = np.asarray(X_tr, dtype=np.float64)
    y_tr = np.asarray(y_tr, dtype=np.float64)
    X_te = np.asarray(X_te, dtype=np.float64)
    if X_tr.ndim != 2 or X_te.ndim != 2 or y_tr.ndim != 1:
        raise ValueError("X_tr and X_te must be 2D; y_tr must be 1D")
    if len(X_tr) == 0 or len(X_te) == 0:
        raise ValueError("Training and test sets must be non-empty")
    if len(X_tr) != len(y_tr):
        raise ValueError("len(X_tr) must equal len(y_tr)")
    if X_tr.shape[1] != X_te.shape[1]:
        raise ValueError("Feature dimension mismatch between X_tr and X_te")
    if not (np.all(np.isfinite(X_tr)) and np.all(np.isfinite(y_tr)) and np.all(np.isfinite(X_te))):
        raise ValueError("Inputs must be finite (no NaN/Inf)")
    return X_tr, y_tr, X_te


def _get_kernel(kernel: str):
    if kernel == "rbf":
        return rbf_kernel
    if kernel == "matern32":
        return matern32_kernel
    raise ValueError(f"Unknown kernel: {kernel!r}; expected 'rbf' or 'matern32'")


def rbf_kernel(
    X1: np.ndarray, X2: np.ndarray, lengthscale: float = 1.0, variance: float = 1.0
) -> np.ndarray:
    if lengthscale <= 0 or variance <= 0:
        raise ValueError("lengthscale and variance must be positive")
    sqdist = cdist(X1, X2, metric="sqeuclidean")
    return variance * np.exp(-0.5 * sqdist / (lengthscale * lengthscale))


def matern32_kernel(
    X1: np.ndarray, X2: np.ndarray, lengthscale: float = 1.0, variance: float = 1.0
) -> np.ndarray:
    if lengthscale <= 0 or variance <= 0:
        raise ValueError("lengthscale and variance must be positive")
    dist = cdist(X1, X2, metric="euclidean")
    z = np.sqrt(3.0) * dist / lengthscale
    return variance * (1.0 + z) * np.exp(-z)


def exact_gp_predict(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    lengthscale: float = 1.0,
    variance: float = 1.0,
    noise_var: float = 0.04,
    kernel: str = "rbf",
    jitter: float = 1e-6,
) -> tuple[np.ndarray, np.ndarray]:
    X_tr, y_tr, X_te = _validate_xy(X_tr, y_tr, X_te)
    if noise_var <= 0:
        raise ValueError("noise_var must be positive")
    kfn = _get_kernel(kernel)
    n = len(X_tr)
    K = kfn(X_tr, X_tr, lengthscale, variance)
    K[np.diag_indices(n)] += noise_var + jitter
    c, lower = cho_factor(K, lower=True)
    alpha = cho_solve((c, lower), y_tr)
    K_s = kfn(X_te, X_tr, lengthscale, variance)
    mean = K_s @ alpha
    v = solve_triangular(c, K_s.T, lower=True)
    var = np.maximum(variance - np.sum(v * v, axis=0) + noise_var, 1e-9)
    return mean, var


def nystrom_gp_predict(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    n_inducing: int = 64,
    lengthscale: float = 1.0,
    variance: float = 1.0,
    noise_var: float = 0.04,
    kernel: str = "rbf",
    seed: int = 0,
    jitter: float = 1e-6,
) -> tuple[np.ndarray, np.ndarray]:
    """Nystrom / Subset-of-Regressors GP with exact Woodbury variance correction."""
    X_tr, y_tr, X_te = _validate_xy(X_tr, y_tr, X_te)
    if noise_var <= 0 or n_inducing < 1:
        raise ValueError("noise_var and n_inducing must be positive")
    kfn = _get_kernel(kernel)
    rng = np.random.default_rng(seed)
    m = min(int(n_inducing), len(X_tr))
    idx = rng.choice(len(X_tr), size=m, replace=False)
    Z = X_tr[idx]

    K_mm = kfn(Z, Z, lengthscale, variance)
    K_mm[np.diag_indices(m)] += jitter
    K_nm = kfn(X_tr, Z, lengthscale, variance)
    K_sm = kfn(X_te, Z, lengthscale, variance)

    # Woodbury: B = K_mm + (1/sigma^2) K_mn K_nm
    B = K_mm + (K_nm.T @ K_nm) / noise_var
    B[np.diag_indices(m)] += jitter
    cB, lowerB = cho_factor(B, lower=True)
    rhs = (K_nm.T @ y_tr) / noise_var
    w = cho_solve((cB, lowerB), rhs)
    mean = K_sm @ w

    # Variance-corrected SoR predictive variance: k** - K_sm K_mm^-1 K_ms + K_sm B^-1 K_ms + sigma^2
    cM, _ = cho_factor(K_mm, lower=True)
    vM = solve_triangular(cM, K_sm.T, lower=True)
    vB = solve_triangular(cB, K_sm.T, lower=True)
    var = np.maximum(variance - np.sum(vM * vM, axis=0) + np.sum(vB * vB, axis=0) + noise_var, 1e-9)
    return mean, var


def rff_gp_predict(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    n_features: int = 128,
    lengthscale: float = 1.0,
    variance: float = 1.0,
    noise_var: float = 0.04,
    seed: int = 0,
    jitter: float = 1e-6,
) -> tuple[np.ndarray, np.ndarray]:
    """Random Fourier Features (Rahimi & Recht 2007) for RBF kernel in weight space."""
    X_tr, y_tr, X_te = _validate_xy(X_tr, y_tr, X_te)
    if noise_var <= 0 or n_features < 1 or lengthscale <= 0 or variance <= 0:
        raise ValueError("Invalid positive hyperparameters")
    rng = np.random.default_rng(seed)
    d = X_tr.shape[1]
    D = int(n_features)
    W = rng.normal(0.0, 1.0 / lengthscale, size=(d, D))
    b = rng.uniform(0.0, 2.0 * np.pi, size=(1, D))
    scale = np.sqrt(2.0 * variance / D)

    Phi_tr = scale * np.cos(X_tr @ W + b)
    Phi_te = scale * np.cos(X_te @ W + b)

    A = Phi_tr.T @ Phi_tr + (noise_var + jitter) * np.eye(D)
    cA, lowerA = cho_factor(A, lower=True)
    w = cho_solve((cA, lowerA), Phi_tr.T @ y_tr)
    mean = Phi_te @ w
    vA = solve_triangular(cA, Phi_te.T, lower=True)
    var = np.maximum(noise_var * (1.0 + np.sum(vA * vA, axis=0)), 1e-9)
    return mean, var


def local_knn_gp_predict(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    k: int = 40,
    lengthscale: float = 1.0,
    variance: float = 1.0,
    noise_var: float = 0.04,
    kernel: str = "rbf",
) -> tuple[np.ndarray, np.ndarray]:
    """Local KNN GP using cKDTree neighbor lookup."""
    X_tr, y_tr, X_te = _validate_xy(X_tr, y_tr, X_te)
    k = min(int(k), len(X_tr))
    if k < 1:
        raise ValueError("k must be >= 1")
    tree = cKDTree(X_tr)
    _, nn_idx = tree.query(X_te, k=k)
    if k == 1:
        nn_idx = nn_idx[:, None]
    means = np.empty(len(X_te), dtype=np.float64)
    vars_ = np.empty(len(X_te), dtype=np.float64)
    for i in range(len(X_te)):
        idx = nn_idx[i]
        m_i, v_i = exact_gp_predict(
            X_tr[idx], y_tr[idx], X_te[i : i + 1], lengthscale, variance, noise_var, kernel
        )
        means[i] = m_i[0]
        vars_[i] = v_i[0]
    return means, vars_


def gaussian_nll(y_true: np.ndarray, mean: np.ndarray, var: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=np.float64)
    mean = np.asarray(mean, dtype=np.float64)
    var = np.asarray(var, dtype=np.float64)
    if np.any(var <= 0) or not np.all(np.isfinite(var)):
        raise ValueError("var must be strictly positive and finite")
    return float(0.5 * np.mean(np.log(2.0 * np.pi * var) + ((y_true - mean) ** 2) / var))


def make_friedman_5d(
    n_train: int = 800, n_test: int = 250, noise: float = 0.2, seed: int = 0
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Returns (X_tr, y_tr_noisy, X_te, y_te_latent, y_te_noisy) on standardized Friedman 5D."""
    rng = np.random.default_rng(seed)
    X_tr = rng.uniform(0.0, 1.0, size=(n_train, 5))
    X_te = rng.uniform(0.0, 1.0, size=(n_test, 5))

    def f(X):
        raw = (
            10.0 * np.sin(np.pi * X[:, 0] * X[:, 1])
            + 20.0 * (X[:, 2] - 0.5) ** 2
            + 10.0 * X[:, 3]
            + 5.0 * X[:, 4]
        )
        return (raw - 14.4) / 4.8

    y_tr = f(X_tr) + rng.normal(0.0, noise, size=n_train)
    y_te_latent = f(X_te)
    y_te_noisy = y_te_latent + rng.normal(0.0, noise, size=n_test)
    return X_tr, y_tr, X_te, y_te_latent, y_te_noisy
