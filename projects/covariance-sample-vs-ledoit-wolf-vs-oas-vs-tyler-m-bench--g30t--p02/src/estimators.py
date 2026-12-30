"""Covariance Matrix Estimators: Sample, Ledoit-Wolf, OAS, and Regularized Tyler's M-Estimator."""
import numpy as np


def sample_covariance(X: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(axis=0, keepdims=True)
    n = Xc.shape[0]
    return (Xc.T @ Xc) / max(n, 1)


def ledoit_wolf_covariance(X: np.ndarray) -> np.ndarray:
    """Analytical Ledoit-Wolf (2004) shrinkage toward scaled identity mu * I."""
    Xc = X - X.mean(axis=0, keepdims=True)
    n, p = Xc.shape
    S = (Xc.T @ Xc) / n
    mu = np.trace(S) / p
    delta2 = np.sum((S - mu * np.eye(p)) ** 2) / p
    if delta2 < 1e-14:
        return S
    # Estimate beta2 = E[||S - Sigma||_F^2 / p]
    X2 = Xc ** 2
    phi_mat = (X2.T @ X2) / n - S ** 2
    # Exact LW formula: (1/n^2) sum_i ||x_i x_i^T - S||_F^2 / p
    sq_norms = np.sum(Xc ** 2, axis=1)
    beta2 = (np.mean(sq_norms ** 2) - np.sum(S ** 2)) / (n * p)
    beta2 = min(max(beta2, 0.0), delta2)
    alpha = float(np.clip(beta2 / delta2, 0.0, 1.0))
    return (1.0 - alpha) * S + alpha * mu * np.eye(p)


def oas_covariance(X: np.ndarray) -> np.ndarray:
    """Oracle Approximating Shrinkage (Chen et al., IEEE TSP 2010)."""
    Xc = X - X.mean(axis=0, keepdims=True)
    n, p = Xc.shape
    S = (Xc.T @ Xc) / n
    tr_s = np.trace(S)
    mu = tr_s / p
    tr_s2 = np.sum(S ** 2)
    num = (1.0 - 2.0 / p) * tr_s2 + tr_s ** 2
    den = (n + 1.0 - 2.0 / p) * (tr_s2 - (tr_s ** 2) / p)
    rho = 1.0 if den <= 1e-14 else float(np.clip(num / den, 0.0, 1.0))
    return (1.0 - rho) * S + rho * mu * np.eye(p)


def tyler_m_covariance(X: np.ndarray, reg: float = 0.05, max_iter: int = 80, tol: float = 1e-6) -> np.ndarray:
    """Regularized Tyler's M-Estimator (Chen et al. 2011) with robust scale matching."""
    # Center via componentwise median for robustness to outliers
    Xc = X - np.median(X, axis=0, keepdims=True)
    n, p = Xc.shape
    Sigma = np.eye(p)
    for _ in range(max_iter):
        Sigma_inv = np.linalg.pinv(Sigma)
        # Quadratic forms d_i = x_i^T Sigma^{-1} x_i
        quad = np.einsum("ij,jk,ik->i", Xc, Sigma_inv, Xc)
        quad = np.maximum(quad, 1e-10)
        weights = p / quad
        S_new = (Xc.T * weights) @ Xc / n
        S_new = (1.0 - reg) * S_new + reg * (np.trace(S_new) / p) * np.eye(p)
        S_new = S_new * (p / max(np.trace(S_new), 1e-12))
        diff = np.linalg.norm(S_new - Sigma, ord="fro") / max(np.linalg.norm(Sigma, ord="fro"), 1e-12)
        Sigma = S_new
        if diff < tol:
            break
    # Match overall scale via MAD squared median so Frobenius & GMV comparisons are well-scaled
    mad = np.median(np.abs(Xc), axis=0) / 0.67448975
    scale = float(np.mean(mad ** 2))
    return Sigma * max(scale, 1e-6)
