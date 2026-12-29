"""Distribution-free prediction intervals: Split Conformal, CQR, and Residual Bootstrap."""
from __future__ import annotations
import math
from typing import Dict, Tuple
import numpy as np


def _poly_features(x: np.ndarray, degree: int = 3) -> np.ndarray:
    x = np.asarray(x, dtype=float).reshape(-1)
    cols = [np.ones_like(x)] + [x ** d for d in range(1, degree + 1)]
    return np.column_stack(cols)


def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float = 1e-3) -> np.ndarray:
    d = X.shape[1]
    reg = lam * np.eye(d)
    reg[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + reg, X.T @ y)


def fit_linear_quantile(X: np.ndarray, y: np.ndarray, tau: float, steps: int = 120, eps: float = 1e-4) -> np.ndarray:
    """IRLS approximation to linear quantile regression (pinball loss)."""
    if not (0.0 < tau < 1.0):
        raise ValueError("tau must be in (0, 1)")
    w = fit_ridge(X, y, lam=1e-2)
    d = X.shape[1]
    reg = 1e-3 * np.eye(d)
    reg[0, 0] = 0.0
    for _ in range(steps):
        r = y - X @ w
        abs_r = np.maximum(np.abs(r), eps)
        # Pinball subgradient weight
        wt = np.where(r >= 0.0, tau, 1.0 - tau) / abs_r
        XtW = X.T * wt
        w_new = np.linalg.solve(XtW @ X + reg, XtW @ y)
        if np.max(np.abs(w_new - w)) < 1e-6:
            w = w_new
            break
        w = w_new
    return w


def finite_sample_quantile(scores: np.ndarray, alpha: float) -> float:
    n = len(scores)
    if n == 0:
        raise ValueError("calibration scores cannot be empty")
    q_idx = int(math.ceil((n + 1) * (1.0 - alpha))) - 1
    q_idx = min(max(q_idx, 0), n - 1)
    return float(np.sort(scores)[q_idx])


class SplitConformalRegressor:
    def __init__(self, degree: int = 3):
        self.degree = degree
        self.w = None
        self.q_hat = 0.0

    def fit_calibrate(self, x_tr: np.ndarray, y_tr: np.ndarray, x_cal: np.ndarray, y_cal: np.ndarray, alpha: float = 0.1):
        self.w = fit_ridge(_poly_features(x_tr, self.degree), y_tr)
        pred_cal = _poly_features(x_cal, self.degree) @ self.w
        scores = np.abs(y_cal - pred_cal)
        self.q_hat = finite_sample_quantile(scores, alpha)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        mu = _poly_features(x, self.degree) @ self.w
        return mu - self.q_hat, mu + self.q_hat


class ConformalizedQuantileRegressor:
    """Romano et al. (2019) Conformalized Quantile Regression (CQR)."""

    def __init__(self, degree: int = 3):
        self.degree = degree
        self.w_lo = None
        self.w_hi = None
        self.q_hat = 0.0

    def fit_calibrate(self, x_tr: np.ndarray, y_tr: np.ndarray, x_cal: np.ndarray, y_cal: np.ndarray, alpha: float = 0.1):
        X_tr = _poly_features(x_tr, self.degree)
        self.w_lo = fit_linear_quantile(X_tr, y_tr, alpha / 2.0)
        self.w_hi = fit_linear_quantile(X_tr, y_tr, 1.0 - alpha / 2.0)
        X_cal = _poly_features(x_cal, self.degree)
        lo_cal = X_cal @ self.w_lo
        hi_cal = X_cal @ self.w_hi
        scores = np.maximum(lo_cal - y_cal, y_cal - hi_cal)
        self.q_hat = finite_sample_quantile(scores, alpha)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        X = _poly_features(x, self.degree)
        lo = X @ self.w_lo - self.q_hat
        hi = X @ self.w_hi + self.q_hat
        return np.minimum(lo, hi), np.maximum(lo, hi)


class ResidualBootstrapRegressor:
    def __init__(self, degree: int = 3):
        self.degree = degree
        self.w = None
        self.lo_res = 0.0
        self.hi_res = 0.0

    def fit(self, x_all: np.ndarray, y_all: np.ndarray, alpha: float = 0.1):
        X = _poly_features(x_all, self.degree)
        self.w = fit_ridge(X, y_all)
        res = y_all - X @ self.w
        self.lo_res = float(np.quantile(res, alpha / 2.0))
        self.hi_res = float(np.quantile(res, 1.0 - alpha / 2.0))
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        mu = _poly_features(x, self.degree) @ self.w
        return mu + self.lo_res, mu + self.hi_res


def evaluate_intervals(x: np.ndarray, y: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> Dict[str, float]:
    covered = (y >= lo) & (y <= hi)
    marginal = float(np.mean(covered))
    width = float(np.mean(hi - lo))
    # Worst-slice conditional coverage across 4 quantile bins of |x|
    edges = np.quantile(np.abs(x), [0.0, 0.25, 0.5, 0.75, 1.0])
    slice_covs = []
    for i in range(4):
        mask = (np.abs(x) >= edges[i]) & (np.abs(x) <= edges[i + 1] + 1e-12)
        if np.any(mask):
            slice_covs.append(float(np.mean(covered[mask])))
    worst_slice = min(slice_covs) if slice_covs else marginal
    return {"marginal_coverage": marginal, "worst_slice_coverage": worst_slice, "mean_width": width}
