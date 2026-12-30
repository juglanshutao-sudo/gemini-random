"""Blind Source Separation (ICA): FastICA Symmetric/Deflation, Natural-Gradient Infomax, PCA Whitening."""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment


def whiten(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Center and ZCA/PCA whiten X of shape (n_features, n_samples)."""
    mean = X.mean(axis=1, keepdims=True)
    Xc = X - mean
    cov = (Xc @ Xc.T) / Xc.shape[1]
    eigvals, eigvecs = np.linalg.eigh(cov)
    eigvals = np.maximum(eigvals, 1e-12)
    K = (eigvecs / np.sqrt(eigvals)) @ eigvecs.T
    Z = K @ Xc
    return Z, K, mean


def _sym_decorrelate(W: np.ndarray) -> np.ndarray:
    s, u = np.linalg.eigh(W @ W.T)
    s = np.maximum(s, 1e-12)
    return (u * (1.0 / np.sqrt(s))) @ u.T @ W


def fastica_symmetric(X: np.ndarray, W_init: np.ndarray, max_iter: int = 200, tol: float = 1e-5) -> tuple[np.ndarray, np.ndarray]:
    Z, K, _ = whiten(X)
    W = _sym_decorrelate(W_init.copy())
    n_samples = Z.shape[1]
    for _ in range(max_iter):
        WX = W @ Z
        g = np.tanh(WX)
        g_prime = 1.0 - g * g
        W_new = (g @ Z.T) / n_samples - (g_prime.mean(axis=1, keepdims=True)) * W
        W_new = _sym_decorrelate(W_new)
        lim = float(np.max(np.abs(np.abs(np.diag(W_new @ W.T)) - 1.0)))
        W = W_new
        if lim < tol:
            break
    S_hat = W @ Z
    return S_hat, W @ K


def fastica_deflation(X: np.ndarray, W_init: np.ndarray, max_iter: int = 200, tol: float = 1e-5) -> tuple[np.ndarray, np.ndarray]:
    Z, K, _ = whiten(X)
    m, n_samples = Z.shape
    W = np.zeros((m, m), dtype=np.float64)
    for i in range(m):
        w = W_init[i].copy()
        w /= np.linalg.norm(w) + 1e-12
        for _ in range(max_iter):
            wx = w @ Z
            g = np.tanh(wx)
            gp = 1.0 - g * g
            w_new = (Z @ g) / n_samples - gp.mean() * w
            if i > 0:
                w_new -= (W[:i] @ w_new) @ W[:i]
            w_new /= np.linalg.norm(w_new) + 1e-12
            if abs(abs(float(np.dot(w_new, w))) - 1.0) < tol:
                w = w_new
                break
            w = w_new
        W[i] = w
    return W @ Z, W @ K


def infomax_natural_grad(X: np.ndarray, W_init: np.ndarray, max_iter: int = 250, lr: float = 0.08) -> tuple[np.ndarray, np.ndarray]:
    """Extended Infomax using Amari natural gradient with adaptive sub/super-Gaussian switching."""
    Z, K, _ = whiten(X)
    m, n_samples = Z.shape
    W = _sym_decorrelate(W_init.copy())
    I = np.eye(m)
    for it in range(max_iter):
        Y = W @ Z
        # Estimate kurtosis sign per component (extended Infomax)
        m4 = np.mean(Y ** 4, axis=1)
        m2 = np.mean(Y ** 2, axis=1) + 1e-12
        kurt = m4 / (m2 ** 2) - 3.0
        signs = np.where(kurt >= 0.0, 1.0, -1.0)[:, None]
        phi = np.tanh(Y)
        # Natural gradient step: dW = (I - (signs * tanh(Y) + Y) Y^T / N) W
        # For super-Gaussian (+1): score ~ 2 tanh(y); for sub-Gaussian (-1): score ~ y - tanh(y)
        psi = np.where(signs > 0, 2.0 * phi, Y - phi)
        grad = (I - (psi @ Y.T) / n_samples) @ W
        step = lr / (1.0 + 0.01 * it)
        W = W + step * grad
        # Keep scale bounded
        W /= np.maximum(np.linalg.norm(W, axis=1, keepdims=True), 1e-6)
    return W @ Z, W @ K


def pca_baseline(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mean = X.mean(axis=1, keepdims=True)
    Xc = X - mean
    cov = (Xc @ Xc.T) / Xc.shape[1]
    eigvals, eigvecs = np.linalg.eigh(cov)
    idx = np.argsort(eigvals)[::-1]
    eigvals = np.maximum(eigvals[idx], 1e-12)
    eigvecs = eigvecs[:, idx]
    W = (eigvecs / np.sqrt(eigvals)).T
    return W @ Xc, W


def amari_error(W_unmix: np.ndarray, A_mix: np.ndarray) -> float:
    """Permutation- and scale-invariant Amari index (0 = perfect separation)."""
    P = np.abs(W_unmix @ A_mix)
    m = P.shape[0]
    row_term = np.sum(np.sum(P, axis=1) / np.maximum(np.max(P, axis=1), 1e-12) - 1.0)
    col_term = np.sum(np.sum(P, axis=0) / np.maximum(np.max(P, axis=0), 1e-12) - 1.0)
    return float((row_term + col_term) / (2.0 * m * (m - 1)))


def mean_sir_db(S_true: np.ndarray, S_est: np.ndarray) -> float:
    """Optimal-permutation Signal-to-Interference Ratio in dB."""
    m = S_true.shape[0]
    St = (S_true - S_true.mean(axis=1, keepdims=True)) / (S_true.std(axis=1, keepdims=True) + 1e-12)
    Se = (S_est - S_est.mean(axis=1, keepdims=True)) / (S_est.std(axis=1, keepdims=True) + 1e-12)
    corr = np.abs((St @ Se.T) / St.shape[1])
    row_ind, col_ind = linear_sum_assignment(-corr)
    sirs = []
    for r, c in zip(row_ind, col_ind):
        rho = min(float(corr[r, c]), 1.0 - 1e-9)
        sirs.append(10.0 * np.log10((rho ** 2) / max(1.0 - rho ** 2, 1e-12)))
    return float(np.mean(sirs))


def generate_sources(regime: str, n_samples: int, rng: np.random.Generator) -> np.ndarray:
    t = np.linspace(0, 8 * np.pi, n_samples)
    if regime == "super_gaussian":
        s1 = rng.laplace(0, 1, n_samples)
        s2 = rng.standard_t(df=3.5, size=n_samples)
        s3 = np.sign(rng.standard_normal(n_samples)) * (rng.exponential(1.0, n_samples) ** 1.4)
        s4 = rng.laplace(0, 1, n_samples) * (np.sin(2.3 * t) > 0.2)
    elif regime == "sub_gaussian":
        s1 = rng.uniform(-1, 1, n_samples)
        s2 = np.sin(2.0 * t + rng.uniform(0, 2 * np.pi))
        s3 = 2.0 * ((t * 0.7) % 1.0) - 1.0  # sawtooth
        s4 = np.sign(np.sin(3.7 * t + rng.uniform(0, 2 * np.pi)))
    else:  # mixed_noisy
        s1 = rng.laplace(0, 1, n_samples)
        s2 = rng.uniform(-1, 1, n_samples)
        s3 = np.sin(2.5 * t + rng.uniform(0, 2 * np.pi))
        s4 = rng.standard_t(df=4.0, size=n_samples)
    S = np.vstack([s1, s2, s3, s4])
    S = (S - S.mean(axis=1, keepdims=True)) / (S.std(axis=1, keepdims=True) + 1e-12)
    return S
