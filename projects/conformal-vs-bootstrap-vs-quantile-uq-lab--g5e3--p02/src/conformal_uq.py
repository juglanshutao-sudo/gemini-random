"""Distribution-free prediction intervals (V2): Split Conformal, Weighted Conformal, CQR, True Residual Bootstrap."""
from __future__ import annotations
import math
from typing import Callable, Dict, Tuple
import numpy as np


def _poly_features(x: np.ndarray, degree: int = 3) -> np.ndarray:
    if degree < 0:
        raise ValueError("degree must be >= 0")
    x = np.asarray(x, dtype=float).reshape(-1)
    return np.column_stack([np.ones_like(x)] + [x ** d for d in range(1, degree + 1)])


def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float = 1e-3) -> np.ndarray:
    if len(X) != len(y) or len(X) == 0:
        raise ValueError("X and y must be non-empty and equal length")
    d = X.shape[1]
    reg = lam * np.eye(d)
    reg[0, 0] = 1e-8
    return np.linalg.solve(X.T @ X + reg, X.T @ y)


def fit_linear_quantile(X: np.ndarray, y: np.ndarray, tau: float, steps: int = 120, eps: float = 1e-4) -> np.ndarray:
    if not (0.0 < tau < 1.0):
        raise ValueError("tau must be in (0, 1)")
    w = fit_ridge(X, y, lam=1e-2)
    d = X.shape[1]
    reg = 1e-3 * np.eye(d)
    reg[0, 0] = 1e-8
    for _ in range(steps):
        r = y - X @ w
        wt = np.where(r >= 0.0, tau, 1.0 - tau) / np.maximum(np.abs(r), eps)
        XtW = X.T * wt
        w_new = np.linalg.solve(XtW @ X + reg, XtW @ y)
        if np.max(np.abs(w_new - w)) < 1e-6:
            return w_new
        w = w_new
    return w


def finite_sample_quantile(scores: np.ndarray, alpha: float) -> float:
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    n = len(scores)
    if n == 0:
        raise ValueError("calibration scores cannot be empty")
    k = int(math.ceil((n + 1) * (1.0 - alpha)))
    if k > n:
        return float("inf")
    return float(np.sort(scores)[max(k - 1, 0)])


def weighted_conformal_quantile(scores: np.ndarray, weights: np.ndarray, test_weight: float, alpha: float) -> float:
    """Tibshirani et al. (2019) likelihood-ratio weighted conformal quantile."""
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    order = np.argsort(scores)
    s_sorted = scores[order]
    w_sorted = weights[order]
    denom = float(np.sum(w_sorted)) + float(test_weight)
    probs = w_sorted / denom
    cdf = np.cumsum(probs)
    idx = int(np.searchsorted(cdf, 1.0 - alpha, side="left"))
    if idx >= len(s_sorted):
        return float("inf")
    return float(s_sorted[idx])


class SplitConformalRegressor:
    def __init__(self, degree: int = 3):
        self.degree = degree
        self.w = None
        self.q_hat = 0.0

    def fit_calibrate(self, x_tr: np.ndarray, y_tr: np.ndarray, x_cal: np.ndarray, y_cal: np.ndarray, alpha: float = 0.1):
        self.w = fit_ridge(_poly_features(x_tr, self.degree), y_tr)
        scores = np.abs(y_cal - _poly_features(x_cal, self.degree) @ self.w)
        self.q_hat = finite_sample_quantile(scores, alpha)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self.w is None:
            raise RuntimeError("model not fitted")
        mu = _poly_features(x, self.degree) @ self.w
        return mu - self.q_hat, mu + self.q_hat


class WeightedConformalRegressor:
    """Tibshirani et al. (2019) importance-weighted split conformal regressor for covariate shift."""

    def __init__(self, weight_fn: Callable[[np.ndarray], np.ndarray], degree: int = 3):
        self.weight_fn = weight_fn
        self.degree = degree
        self.w = None
        self.cal_scores = None
        self.cal_weights = None
        self.alpha = 0.1

    def fit_calibrate(self, x_tr: np.ndarray, y_tr: np.ndarray, x_cal: np.ndarray, y_cal: np.ndarray, alpha: float = 0.1):
        self.alpha = alpha
        self.w = fit_ridge(_poly_features(x_tr, self.degree), y_tr)
        self.cal_scores = np.abs(y_cal - _poly_features(x_cal, self.degree) @ self.w)
        self.cal_weights = np.maximum(self.weight_fn(x_cal), 1e-8)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self.w is None:
            raise RuntimeError("model not fitted")
        mu = _poly_features(x, self.degree) @ self.w
        tw = np.maximum(self.weight_fn(x), 1e-8)
        qs = np.array([weighted_conformal_quantile(self.cal_scores, self.cal_weights, float(w_i), self.alpha) for w_i in tw])
        return mu - qs, mu + qs


class ConformalizedQuantileRegressor:
    """Romano et al. (2019) CQR with consistent non-crossing enforcement."""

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
        raw_lo, raw_hi = X_cal @ self.w_lo, X_cal @ self.w_hi
        lo_cal, hi_cal = np.minimum(raw_lo, raw_hi), np.maximum(raw_lo, raw_hi)
        scores = np.maximum(lo_cal - y_cal, y_cal - hi_cal)
        self.q_hat = finite_sample_quantile(scores, alpha)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self.w_lo is None:
            raise RuntimeError("model not fitted")
        X = _poly_features(x, self.degree)
        raw_lo, raw_hi = X @ self.w_lo, X @ self.w_hi
        lo = np.minimum(raw_lo, raw_hi) - self.q_hat
        hi = np.maximum(raw_lo, raw_hi) + self.q_hat
        return np.minimum(lo, hi), np.maximum(lo, hi)


class ResidualBootstrapRegressor:
    """True residual bootstrap resampling B=80 refits + predictive residual draws."""

    def __init__(self, degree: int = 3, n_boot: int = 80, seed: int = 42):
        self.degree = degree
        self.n_boot = n_boot
        self.seed = seed
        self.w_boot = None
        self.res = None
        self.alpha = 0.1

    def fit(self, x_all: np.ndarray, y_all: np.ndarray, alpha: float = 0.1):
        self.alpha = alpha
        X = _poly_features(x_all, self.degree)
        w0 = fit_ridge(X, y_all)
        fitted = X @ w0
        self.res = y_all - fitted
        rng = np.random.default_rng(self.seed)
        n = len(y_all)
        ws = []
        for _ in range(self.n_boot):
            r_star = rng.choice(self.res, size=n, replace=True)
            ws.append(fit_ridge(X, fitted + r_star))
        self.w_boot = np.stack(ws, axis=0)  # (B, d)
        return self

    def predict_interval(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self.w_boot is None:
            raise RuntimeError("model not fitted")
        X = _poly_features(x, self.degree)
        preds = X @ self.w_boot.T  # (n_te, B)
        rng = np.random.default_rng(self.seed + 999)
        noise = rng.choice(self.res, size=preds.shape, replace=True)
        y_star = preds + noise
        lo = np.quantile(y_star, self.alpha / 2.0, axis=1)
        hi = np.quantile(y_star, 1.0 - self.alpha / 2.0, axis=1)
        return lo, hi


def evaluate_intervals(x: np.ndarray, y: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> Dict[str, float]:
    covered = (y >= lo) & (y <= hi)
    marginal = float(np.mean(covered))
    width = float(np.mean(hi - lo))
    # Disjoint equal-sized quantile slices on signed x (handles ties without double-counting)
    order = np.argsort(x)
    slices = np.array_split(order, 4)
    slice_covs = [float(np.mean(covered[idx])) for idx in slices if len(idx) > 0]
    worst_slice = min(slice_covs) if slice_covs else marginal
    return {"marginal_coverage": marginal, "worst_slice_coverage": worst_slice, "mean_width": width}
