"""Robust Linear Regression Estimators (V2): OLS, Huber IRLS, Data-Driven RANSAC, Condition-Guarded Theil-Sen."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def _design(X: np.ndarray) -> np.ndarray:
    return np.hstack([X, np.ones((X.shape[0], 1), dtype=np.float64)])


def fit_ols(X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, float]:
    Xd = _design(X)
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    return beta[:-1], float(beta[-1])


def fit_huber_irls(X: np.ndarray, y: np.ndarray, delta: float = 1.345, max_iter: int = 50, tol: float = 1e-6) -> Tuple[np.ndarray, float]:
    """Huber M-estimator solved by IRLS with zero-centered MAD residual scale."""
    Xd = _design(X)
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    for _ in range(max_iter):
        r = y - Xd @ beta
        mad = float(np.median(np.abs(r))) * 1.4826
        scale = max(mad, 1e-6)
        u = np.abs(r) / scale
        w = np.where(u <= delta, 1.0, delta / np.maximum(u, 1e-12))
        Xw = Xd * w[:, None]
        beta_new = np.linalg.solve(Xw.T @ Xd + 1e-9 * np.eye(Xd.shape[1]), Xw.T @ y)
        if float(np.linalg.norm(beta_new - beta)) < tol:
            beta = beta_new
            break
        beta = beta_new
    return beta[:-1], float(beta[-1])


def fit_ransac(
    X: np.ndarray,
    y: np.ndarray,
    n_trials: int = 220,
    resid_thresh: float | None = None,
    seed: int = 42,
) -> Tuple[np.ndarray, float]:
    """RANSAC with purely data-driven residual threshold (no oracle sigma leakage) and n >= d+1 guard."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    min_samples = d + 1
    if n < min_samples:
        return fit_huber_irls(X, y)
    Xd = _design(X)
    if resid_thresh is None:
        # Stage-1 LMedS (Rousseeuw 1984) 50%-breakdown scale estimator (zero oracle leakage, immune to bad leverage)
        best_med = float("inf")
        for _ in range(min(80, n_trials)):
            idx0 = rng.choice(n, size=min_samples, replace=False)
            Xs0 = Xd[idx0]
            if np.linalg.cond(Xs0) > 1e8:
                continue
            b0 = np.linalg.solve(Xs0, y[idx0])
            med_r = float(np.median(np.abs(y - Xd @ b0)))
            if med_r < best_med:
                best_med = med_r
        sigma_lmeds = 1.4826 * best_med if np.isfinite(best_med) else 1.0
        resid_thresh = max(0.25, 2.5 * sigma_lmeds)

    best_inliers = np.zeros(n, dtype=bool)
    best_count = -1
    best_loss = float("inf")

    for _ in range(n_trials):
        idx = rng.choice(n, size=min_samples, replace=False)
        Xs = Xd[idx]
        if np.linalg.cond(Xs) > 1e8:
            continue
        beta = np.linalg.solve(Xs, y[idx])
        resid = np.abs(y - Xd @ beta)
        inliers = resid <= resid_thresh
        cnt = int(np.sum(inliers))
        loss = float(np.sum(np.minimum(resid, resid_thresh) ** 2))
        if cnt > best_count or (cnt == best_count and loss < best_loss):
            best_count = cnt
            best_loss = loss
            best_inliers = inliers

    if best_count >= min_samples:
        beta, *_ = np.linalg.lstsq(Xd[best_inliers], y[best_inliers], rcond=None)
        return beta[:-1], float(beta[-1])
    return fit_huber_irls(X, y)


def fit_theil_sen(X: np.ndarray, y: np.ndarray, max_subsamples: int = 500, seed: int = 42) -> Tuple[np.ndarray, float]:
    """Theil-Sen median-of-subsamples estimator with scale-invariant condition-number guard and empty-slope protection."""
    n, d = X.shape
    if n < d + 1:
        return fit_huber_irls(X, y)
    if d == 1:
        xv = X[:, 0]
        slopes = []
        for i in range(n):
            dx = xv[i + 1:] - xv[i]
            dy = y[i + 1:] - y[i]
            mask = np.abs(dx) > 1e-12
            if np.any(mask):
                slopes.extend((dy[mask] / dx[mask]).tolist())
        if not slopes:
            return np.zeros(1, dtype=np.float64), float(np.median(y))
        w = float(np.median(slopes))
        b = float(np.median(y - w * xv))
        return np.array([w], dtype=np.float64), b

    # Standardize X before condition-number check so filtering is strictly scale-invariant
    mu = np.mean(X, axis=0)
    sd = np.std(X, axis=0)
    sd_safe = np.where(sd > 1e-12, sd, 1.0)
    Xn = (X - mu) / sd_safe
    rng = np.random.default_rng(seed)
    Xd = _design(Xn)
    betas = []
    for _ in range(max_subsamples):
        idx = rng.choice(n, size=d + 1, replace=False)
        Xs = Xd[idx]
        if np.linalg.cond(Xs) > 1e8:
            continue
        betas.append(np.linalg.solve(Xs, y[idx]))
    if not betas:
        return fit_huber_irls(X, y)
    med_n = np.median(np.vstack(betas), axis=0)
    w_orig = med_n[:-1] / sd_safe
    b_orig = float(np.median(y - X @ w_orig))
    return w_orig, b_orig


def generate_contaminated_data(regime: str, n: int = 240, d: int = 3, seed: int = 42, eps_frac: float | None = None):
    rng = np.random.default_rng(seed)
    true_w = np.array([2.0, -1.5, 1.2][:d], dtype=np.float64)
    true_b = 0.7
    X = rng.normal(0.0, 1.0, size=(n, d))
    y = X @ true_w + true_b + rng.normal(0.0, 0.4, size=n)

    if regime == "gaussian_clean":
        pass
    elif regime == "y_outliers":
        frac = 0.25 if eps_frac is None else eps_frac
        m = int(round(frac * n))
        if m > 0:
            idx = rng.choice(n, size=m, replace=False)
            y[idx] += rng.choice([-1.0, 1.0], size=m) * rng.uniform(12.0, 25.0, size=m)
    elif regime == "bad_leverage":
        frac = 0.20 if eps_frac is None else eps_frac
        m = int(round(frac * n))
        if m > 0:
            idx = rng.choice(n, size=m, replace=False)
            X[idx] = rng.normal(6.0, 0.6, size=(m, d))
            y[idx] = -2.0 * X[idx, 0] + rng.normal(0.0, 0.5, size=m)
    elif regime == "cauchy_heavy_tail":
        y = X @ true_w + true_b + 0.4 * rng.standard_cauchy(size=n)
    else:
        raise ValueError(regime)
    return X, y, true_w, true_b
