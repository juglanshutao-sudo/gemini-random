"""Robust Regression Estimators from scratch: OLS, Huber IRLS (MAD scale), RANSAC, Theil-Sen."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def _add_intercept(X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(X.shape[0], dtype=float), X])


def fit_ols(X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, float]:
    Xa = _add_intercept(X)
    coef, *_ = np.linalg.lstsq(Xa, y, rcond=None)
    return coef[1:], float(coef[0])


def fit_huber_irls(X: np.ndarray, y: np.ndarray, delta: float = 1.35, max_iter: int = 50, tol: float = 1e-6) -> Tuple[np.ndarray, float]:
    """Huber M-estimator via Iteratively Reweighted Least Squares with MAD scale estimate."""
    Xa = _add_intercept(X)
    coef, *_ = np.linalg.lstsq(Xa, y, rcond=None)
    for _ in range(max_iter):
        r = y - Xa @ coef
        mad = float(np.median(np.abs(r - np.median(r)))) * 1.4826
        scale = max(mad, 1e-6)
        u = np.abs(r) / scale
        w = np.where(u <= delta, 1.0, delta / np.maximum(u, 1e-12))
        Xw = Xa * w[:, None]
        new_coef = np.linalg.solve(Xw.T @ Xa + 1e-9 * np.eye(Xa.shape[1]), Xw.T @ y)
        if float(np.linalg.norm(new_coef - coef)) < tol:
            coef = new_coef
            break
        coef = new_coef
    return coef[1:], float(coef[0])


def fit_ransac(X: np.ndarray, y: np.ndarray, n_trials: int = 180, resid_thresh: float | None = None, seed: int = 0) -> Tuple[np.ndarray, float]:
    """RANSAC minimal-subset consensus estimator with final OLS refit on best inlier set."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    Xa = _add_intercept(X)
    min_samples = d + 1
    if resid_thresh is None:
        mad_y = float(np.median(np.abs(y - np.median(y)))) * 1.4826
        resid_thresh = max(0.75, 0.5 * mad_y)

    best_inliers = None
    best_cnt = -1
    best_err = float("inf")
    for _ in range(n_trials):
        idx = rng.choice(n, size=min_samples, replace=False)
        Xs = Xa[idx]
        if np.linalg.matrix_rank(Xs) < min_samples:
            continue
        cand = np.linalg.solve(Xs, y[idx])
        res = np.abs(y - Xa @ cand)
        inl = res <= resid_thresh
        cnt = int(np.sum(inl))
        err = float(np.mean(res[inl])) if cnt > 0 else float("inf")
        if cnt > best_cnt or (cnt == best_cnt and err < best_err):
            best_cnt = cnt
            best_err = err
            best_inliers = inl

    if best_inliers is None or int(np.sum(best_inliers)) < min_samples:
        return fit_huber_irls(X, y)
    coef, *_ = np.linalg.lstsq(Xa[best_inliers], y[best_inliers], rcond=None)
    return coef[1:], float(coef[0])


def fit_theil_sen(X: np.ndarray, y: np.ndarray, max_subsamples: int = 260, seed: int = 0) -> Tuple[np.ndarray, float]:
    """Subsampled multivariate Theil-Sen estimator (componentwise median of minimal-subset OLS solutions)."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    Xa = _add_intercept(X)
    p = d + 1
    if d == 1 and n * (n - 1) // 2 <= max_subsamples:
        slopes = []
        for i in range(n):
            for j in range(i + 1, n):
                dx = X[j, 0] - X[i, 0]
                if abs(dx) > 1e-12:
                    slopes.append((y[j] - y[i]) / dx)
        w = np.array([float(np.median(slopes))])
        b = float(np.median(y - X @ w))
        return w, b
    sols = []
    for _ in range(max_subsamples):
        idx = rng.choice(n, size=p, replace=False)
        Xs = Xa[idx]
        if abs(float(np.linalg.det(Xs))) < 1e-8:
            continue
        sols.append(np.linalg.solve(Xs, y[idx]))
    if not sols:
        return fit_huber_irls(X, y)
    med = np.median(np.asarray(sols), axis=0)
    return med[1:], float(med[0])


def generate_robust_regime(name: str, seed: int, n_train: int = 240, n_test: int = 160, d: int = 3):
    rng = np.random.default_rng(seed)
    beta_true = np.array([2.0, -1.5, 1.0][:d], dtype=float)
    b_true = 0.5
    Xtr = rng.normal(0.0, 1.0, size=(n_train, d))
    Xte = rng.normal(0.0, 1.0, size=(n_test, d))
    ytr = Xtr @ beta_true + b_true + rng.normal(0.0, 0.4, n_train)
    yte = Xte @ beta_true + b_true  # clean test ground truth

    if name == "cauchy_heavy_tail":
        ytr = Xtr @ beta_true + b_true + 0.35 * rng.standard_cauchy(n_train)
    elif name == "vertical_y_outliers_25pct":
        k = int(0.25 * n_train)
        idx = rng.choice(n_train, size=k, replace=False)
        ytr[idx] += rng.choice([-1.0, 1.0], size=k) * rng.uniform(15.0, 30.0, size=k)
    elif name == "bad_leverage_20pct":
        # High-leverage X outliers with corrupted Y (breaks Huber M-estimator, while RANSAC survives!)
        k = int(0.20 * n_train)
        idx = rng.choice(n_train, size=k, replace=False)
        Xtr[idx] = rng.normal(10.0, 1.0, size=(k, d))
        ytr[idx] = -15.0 + rng.normal(0.0, 1.0, size=k)
    return Xtr, ytr, Xte, yte, beta_true, b_true
