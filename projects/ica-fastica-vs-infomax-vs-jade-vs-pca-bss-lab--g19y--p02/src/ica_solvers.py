"""Blind Source Separation (ICA V2): FastICA Sym/Defl, JADE (4th-Order Cumulants), Extended Infomax, PCA."""
from __future__ import annotations

import math
import numpy as np
from scipy.optimize import linear_sum_assignment


def whiten(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Center and ZCA whiten X of shape (n_features, n_samples) using unbiased N-1 covariance."""
    mean = X.mean(axis=1, keepdims=True)
    Xc = X - mean
    cov = (Xc @ Xc.T) / max(Xc.shape[1] - 1, 1)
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
        if float(np.max(np.abs(np.abs(np.diag(W_new @ W.T)) - 1.0))) < tol:
            W = W_new
            break
        W = W_new
    return W @ Z, W @ K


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
                # Two-pass DGKS re-orthogonalization
                w_new -= (W[:i] @ w_new) @ W[:i]
                w_new -= (W[:i] @ w_new) @ W[:i]
            w_new /= np.linalg.norm(w_new) + 1e-12
            if abs(abs(float(np.dot(w_new, w))) - 1.0) < tol:
                w = w_new
                break
            w = w_new
        W[i] = w
    return W @ Z, W @ K


def jade_ica(X: np.ndarray, max_sweeps: int = 60, tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    """Cardoso JADE: Joint Approximate Diagonalization of 4th-order cumulant eigenmatrices."""
    Z, K, _ = whiten(X)
    m, T = Z.shape
    # Build m*(m+1)/2 symmetric cumulant matrices Q_{ij}
    mats = []
    I = np.eye(m)
    for p in range(m):
        for q in range(p, m):
            # E[(z_p z_q) z z^T] - I*delta_pq - e_p e_q^T - e_q e_p^T
            w_pq = Z[p] * Z[q]
            C = (Z * w_pq) @ Z.T / T
            E_pq = np.zeros((m, m))
            E_pq[p, q] = E_pq[q, p] = 1.0
            if p == q:
                C = C - I - 2.0 * E_pq
            else:
                C = math.sqrt(2.0) * (C - E_pq)
            mats.append(C)
    CM = np.array(mats, dtype=np.float64)  # (L, m, m)
    V = np.eye(m, dtype=np.float64)
    for _ in range(max_sweeps):
        max_sin = 0.0
        for p in range(m - 1):
            for q in range(p + 1, m):
                # 2x2 Givens angle maximizing sum_k (M_pp - M_qq)^2 + 4 M_pq^2
                g1 = CM[:, p, p] - CM[:, q, q]
                g2 = CM[:, p, q] + CM[:, q, p]
                ton = float(np.dot(g1, g1) - np.dot(g2, g2))
                toff = float(2.0 * np.dot(g1, g2))
                theta = 0.5 * math.atan2(toff, ton + math.hypot(ton, toff))
                c, s = math.cos(theta), math.sin(theta)
                if abs(s) > max_sin:
                    max_sin = abs(s)
                if abs(s) > 1e-12:
                    # Update rows/cols of CM and V
                    mp = CM[:, p, :].copy()
                    mq = CM[:, q, :].copy()
                    CM[:, p, :] = c * mp + s * mq
                    CM[:, q, :] = -s * mp + c * mq
                    cp_col = CM[:, :, p].copy()
                    cq_col = CM[:, :, q].copy()
                    CM[:, :, p] = c * cp_col + s * cq_col
                    CM[:, :, q] = -s * cp_col + c * cq_col
                    vp = V[:, p].copy()
                    vq = V[:, q].copy()
                    V[:, p] = c * vp + s * vq
                    V[:, q] = -s * vp + c * vq
        if max_sin < tol:
            break
    W = V.T
    return W @ Z, W @ K


def infomax_natural_grad(X: np.ndarray, W_init: np.ndarray, max_iter: int = 400, lr: float = 0.5, tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    """Extended Infomax (Lee-Girolami-Sejnowski) with exact kurtosis switching and Stiefel tangent step."""
    Z, K, _ = whiten(X)
    m, n_samples = Z.shape
    W = _sym_decorrelate(W_init.copy())
    for it in range(max_iter):
        Y = W @ Z
        # Lee-Girolami-Sejnowski switching criterion: sign(E[sech^2(y)]*E[y^2] - E[y*tanh(y)])
        th = np.tanh(Y)
        sech2 = 1.0 - th ** 2
        switch = np.mean(sech2, axis=1) * np.mean(Y ** 2, axis=1) - np.mean(Y * th, axis=1)
        signs = np.where(switch >= 0.0, 1.0, -1.0)[:, None]
        # Natural gradient on whitened orthogonal manifold: skew-symmetric part of -(signs * tanh(Y)) @ Y.T / N
        G = -(signs * th) @ Y.T / n_samples
        skew = 0.5 * (G - G.T)
        step = lr / (1.0 + 0.005 * it)
        W_new = _sym_decorrelate(W + step * (skew @ W))
        if float(np.max(np.abs(np.abs(np.diag(W_new @ W.T)) - 1.0))) < tol:
            W = W_new
            break
        W = W_new
    return W @ Z, W @ K

def pca_baseline(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mean = X.mean(axis=1, keepdims=True)
    Xc = X - mean
    cov = (Xc @ Xc.T) / max(Xc.shape[1] - 1, 1)
    eigvals, eigvecs = np.linalg.eigh(cov)
    idx = np.argsort(eigvals)[::-1]
    eigvals = np.maximum(eigvals[idx], 1e-12)
    eigvecs = eigvecs[:, idx]
    W = (eigvecs / np.sqrt(eigvals)).T
    return W @ Xc, W


def amari_error(W_unmix: np.ndarray, A_mix: np.ndarray) -> float:
    P = np.abs(W_unmix @ A_mix)
    m = P.shape[0]
    if m < 2:
        raise ValueError("Amari index requires at least 2 components")
    row_term = np.sum(np.sum(P, axis=1) / np.maximum(np.max(P, axis=1), 1e-12) - 1.0)
    col_term = np.sum(np.sum(P, axis=0) / np.maximum(np.max(P, axis=0), 1e-12) - 1.0)
    return float((row_term + col_term) / (2.0 * m * (m - 1)))


def mean_sir_db(S_true: np.ndarray, S_est: np.ndarray) -> float:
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
        s4 = rng.laplace(0, 1, n_samples) * (np.sin(2.3 * t + rng.uniform(0, 2 * np.pi)) > 0.2)
    elif regime == "sub_gaussian":
        s1 = rng.uniform(-1, 1, n_samples)
        s2 = np.sin(2.0 * t + rng.uniform(0, 2 * np.pi))
        s3 = 2.0 * (((t * 0.7) + rng.uniform(0, 1.0)) % 1.0) - 1.0
        s4 = np.sign(np.sin(3.7 * t + rng.uniform(0, 2 * np.pi)))
    else:
        s1 = rng.laplace(0, 1, n_samples)
        s2 = rng.uniform(-1, 1, n_samples)
        s3 = np.sin(2.5 * t + rng.uniform(0, 2 * np.pi))
        s4 = rng.standard_t(df=4.0, size=n_samples)
    S = np.vstack([s1, s2, s3, s4])
    S = (S - S.mean(axis=1, keepdims=True)) / (S.std(axis=1, keepdims=True) + 1e-12)
    return S
