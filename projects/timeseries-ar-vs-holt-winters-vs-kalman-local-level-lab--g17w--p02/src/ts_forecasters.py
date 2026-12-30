"""Univariate Time-Series Forecasters: Seasonal Naive, AR(p), Holt-Winters, Joseph Kalman."""
from __future__ import annotations

from typing import Tuple
import numpy as np


def _validate_series(y: np.ndarray, horizon: int) -> np.ndarray:
    arr = np.asarray(y, dtype=np.float64)
    if arr.ndim != 1 or len(arr) == 0:
        raise ValueError("y must be a non-empty 1D array")
    if not np.all(np.isfinite(arr)):
        raise ValueError("y must contain finite values")
    if horizon < 0:
        raise ValueError("horizon must be >= 0")
    return arr


def forecast_seasonal_naive(y: np.ndarray, horizon: int, period: int = 12) -> np.ndarray:
    y = _validate_series(y, horizon)
    if horizon == 0:
        return np.zeros(0, dtype=np.float64)
    if len(y) < period:
        return np.full(horizon, float(y[-1]), dtype=np.float64)
    last_season = y[-period:]
    return np.array([last_season[h % period] for h in range(horizon)], dtype=np.float64)


def forecast_ar_ols(y: np.ndarray, horizon: int, p: int = 12, ridge: float = 1e-3) -> np.ndarray:
    y = _validate_series(y, horizon)
    if horizon == 0:
        return np.zeros(0, dtype=np.float64)
    n = len(y)
    p_eff = min(p, max(1, n // 3))
    if n <= p_eff:
        return np.full(horizon, float(y[-1]), dtype=np.float64)
    rows = n - p_eff
    X = np.ones((rows, p_eff + 1), dtype=np.float64)
    for lag in range(1, p_eff + 1):
        X[:, lag] = y[p_eff - lag : n - lag]
    target = y[p_eff:]
    reg = np.eye(p_eff + 1) * ridge
    reg[0, 0] = 1e-10
    coef = np.linalg.solve(X.T @ X + reg, X.T @ target)

    hist = list(y)
    preds = np.zeros(horizon, dtype=np.float64)
    for h in range(horizon):
        feat = np.empty(p_eff + 1, dtype=np.float64)
        feat[0] = 1.0
        for lag in range(1, p_eff + 1):
            feat[lag] = hist[-lag]
        yhat = float(np.dot(coef, feat))
        preds[h] = yhat
        hist.append(yhat)
    return preds


def _hw_run(
    y: np.ndarray, horizon: int, period: int, alpha: float, beta: float, gamma: float
) -> Tuple[np.ndarray, float]:
    n = len(y)
    if n < 2 * period:
        slope = (y[-1] - y[0]) / max(n - 1, 1)
        return np.array([y[-1] + slope * (h + 1) for h in range(horizon)], dtype=np.float64), 0.0

    # Detrended initial level, trend, and zero-mean seasonal indices
    trend = float(np.mean((y[period : 2 * period] - y[:period]) / period))
    mean_s0 = float(np.mean(y[:period]))
    # Level aligned to end of first season (t = period - 1)
    level = mean_s0 + 0.5 * (period - 1) * trend
    season = np.array(
        [y[i] - (mean_s0 + (i - 0.5 * (period - 1)) * trend) for i in range(period)],
        dtype=np.float64,
    )
    season -= float(np.mean(season))

    sse = 0.0
    # Start recursion at t = period (no double-counting season 0!)
    for t in range(period, n):
        s_idx = t % period
        yhat = level + trend + season[s_idx]
        err = y[t] - yhat
        sse += err * err
        prev_level = level
        level = alpha * (y[t] - season[s_idx]) + (1.0 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * trend
        season[s_idx] = gamma * (y[t] - level) + (1.0 - gamma) * season[s_idx]

    preds = np.array(
        [level + (h + 1) * trend + season[(n + h) % period] for h in range(horizon)],
        dtype=np.float64,
    )
    return preds, sse


def forecast_holt_winters_additive(
    y: np.ndarray,
    horizon: int,
    period: int = 12,
    alpha: float | None = None,
    beta: float | None = None,
    gamma: float | None = None,
) -> np.ndarray:
    """Additive Holt-Winters with detrended seasonal init and optional in-sample SSE tuning."""
    y = _validate_series(y, horizon)
    if horizon == 0:
        return np.zeros(0, dtype=np.float64)
    if alpha is not None and beta is not None and gamma is not None:
        preds, _ = _hw_run(y, horizon, period, alpha, beta, gamma)
        return preds
    best_sse = float("inf")
    best_preds = None
    for a in (0.15, 0.35, 0.65):
        for b in (0.05, 0.15):
            for g in (0.15, 0.35):
                preds, sse = _hw_run(y, horizon, period, a, b, g)
                if sse < best_sse:
                    best_sse = sse
                    best_preds = preds
    assert best_preds is not None
    return best_preds


def forecast_kalman_local_trend(
    y: np.ndarray,
    horizon: int,
    q_level: float = 0.05,
    q_trend: float = 0.005,
    r_obs: float = 0.5,
    return_cov: bool = False,
):
    """Scalar-optimized Local Linear Trend Kalman Filter with Joseph-stabilized PSD covariance."""
    y = _validate_series(y, horizon)
    if q_level < 0 or q_trend < 0 or r_obs <= 0:
        raise ValueError("Noise variances must satisfy q >= 0, r_obs > 0")
    x0 = float(y[0])
    x1 = float(y[1] - y[0]) if len(y) > 1 else 0.0
    var_y = max(float(np.var(y)), 1.0)
    p00, p01, p11 = var_y, 0.0, var_y * 0.1

    for t in range(1, len(y)):
        # Predict: F = [[1, 1], [0, 1]]
        xp0 = x0 + x1
        xp1 = x1
        pp00 = p00 + 2.0 * p01 + p11 + q_level
        pp01 = p01 + p11
        pp11 = p11 + q_trend

        # Innovation & Kalman gain (H = [1, 0])
        S = pp00 + r_obs
        k0 = pp00 / S
        k1 = pp01 / S
        innov = float(y[t]) - xp0
        x0 = xp0 + k0 * innov
        x1 = xp1 + k1 * innov

        # Joseph stabilized covariance update: (I - K H) P_pred (I - K H)^T + K R K^T
        a = 1.0 - k0
        n00 = a * a * pp00 + k0 * k0 * r_obs
        n01 = a * (-k1 * pp00 + pp01) + k0 * k1 * r_obs
        n11 = k1 * k1 * pp00 - 2.0 * k1 * pp01 + pp11 + k1 * k1 * r_obs
        p00, p01, p11 = n00, n01, n11

    preds = np.array([x0 + (h + 1) * x1 for h in range(horizon)], dtype=np.float64)
    if return_cov:
        P = np.array([[p00, p01], [p01, p11]], dtype=np.float64)
        return preds, P
    return preds


def mase(y_train: np.ndarray, y_true: np.ndarray, y_pred: np.ndarray, period: int = 12) -> float:
    denom = float(np.mean(np.abs(y_train[period:] - y_train[:-period]))) if len(y_train) > period else float(np.mean(np.abs(np.diff(y_train))))
    return float(np.mean(np.abs(y_true - y_pred)) / max(denom, 1e-9))


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(100.0 * np.mean(2.0 * np.abs(y_pred - y_true) / np.maximum(np.abs(y_true) + np.abs(y_pred), 1e-9)))


def make_ts_regime(n: int, regime: str, seed: int, period: int = 12) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float64)
    if regime == "linear_trend":
        return 20.0 + 0.45 * t + rng.normal(0.0, 1.2, size=n)
    if regime == "additive_seasonal":
        season = 8.0 * np.sin(2.0 * np.pi * t / period) + 3.0 * np.cos(4.0 * np.pi * t / period)
        return 30.0 + 0.15 * t + season + rng.normal(0.0, 1.0, size=n)
    if regime == "ar_damped":
        y = np.zeros(n, dtype=np.float64)
        y[0], y[1] = 20.0, 20.5
        for i in range(2, n):
            y[i] = 4.0 + 1.15 * y[i - 1] - 0.35 * y[i - 2] + rng.normal(0.0, 1.0)
        return y
    if regime == "level_shift_break":
        base = 25.0 + 4.0 * np.sin(2.0 * np.pi * t / period)
        base[t >= 75] += 14.0
        return base + rng.normal(0.0, 1.0, size=n)
    raise ValueError(f"Unknown regime: {regime}")
