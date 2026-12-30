"""Univariate Time-Series Forecasters: Seasonal Naive, AR(p) Ridge-OLS, Holt-Winters, Local Linear Trend Kalman."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def forecast_seasonal_naive(y: np.ndarray, horizon: int, period: int = 12) -> np.ndarray:
    if len(y) < period:
        return np.full(horizon, float(y[-1]), dtype=np.float64)
    last_season = y[-period:]
    reps = int(np.ceil(horizon / period))
    return np.tile(last_season, reps)[:horizon].astype(np.float64)


def forecast_ar_ols(y: np.ndarray, horizon: int, p: int = 12, ridge: float = 1e-3) -> np.ndarray:
    """Autoregressive AR(p) with intercept + mild Ridge regularization for recursive h-step forecasting."""
    n = len(y)
    p_eff = min(p, max(1, n // 3))
    rows = n - p_eff
    X = np.ones((rows, p_eff + 1), dtype=np.float64)
    for lag in range(1, p_eff + 1):
        X[:, lag] = y[p_eff - lag:n - lag]
    target = y[p_eff:]
    reg = np.eye(p_eff + 1) * ridge
    reg[0, 0] = 0.0
    coef = np.linalg.solve(X.T @ X + reg, X.T @ target)
    buf = list(map(float, y))
    preds = np.zeros(horizon, dtype=np.float64)
    for h in range(horizon):
        feat = [1.0] + [buf[-lag] for lag in range(1, p_eff + 1)]
        val = float(np.dot(coef, feat))
        preds[h] = val
        buf.append(val)
    return preds


def forecast_holt_winters_additive(
    y: np.ndarray, horizon: int, period: int = 12, alpha: float = 0.3, beta: float = 0.1, gamma: float = 0.25
) -> np.ndarray:
    """Additive Holt-Winters Triple Exponential Smoothing."""
    n = len(y)
    if n < 2 * period:
        return forecast_seasonal_naive(y, horizon, period)
    level = float(np.mean(y[:period]))
    trend = float((np.mean(y[period:2 * period]) - np.mean(y[:period])) / period)
    season = [float(y[i] - level) for i in range(period)]
    for t in range(n):
        s_idx = t % period
        val = float(y[t])
        prev_level = level
        level = alpha * (val - season[s_idx]) + (1.0 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * trend
        season[s_idx] = gamma * (val - level) + (1.0 - gamma) * season[s_idx]
    preds = np.zeros(horizon, dtype=np.float64)
    for h in range(1, horizon + 1):
        preds[h - 1] = level + h * trend + season[(n + h - 1) % period]
    return preds


def forecast_kalman_local_trend(
    y: np.ndarray, horizon: int, q_level: float = 0.05, q_trend: float = 0.005, r_obs: float = 0.5
) -> np.ndarray:
    """State-space Local Linear Trend (level + slope) Kalman Filter."""
    F = np.array([[1.0, 1.0], [0.0, 1.0]], dtype=np.float64)
    H = np.array([[1.0, 0.0]], dtype=np.float64)
    Q = np.diag([q_level, q_trend])
    R = np.array([[r_obs]], dtype=np.float64)
    x = np.array([float(y[0]), float(y[1] - y[0]) if len(y) > 1 else 0.0], dtype=np.float64)
    P = np.eye(2, dtype=np.float64) * 5.0
    for val in y:
        # Predict
        x_pred = F @ x
        P_pred = F @ P @ F.T + Q
        # Update
        innov = float(val) - float((H @ x_pred)[0])
        S = float((H @ P_pred @ H.T + R)[0, 0])
        K = (P_pred @ H.T).ravel() / max(S, 1e-12)
        x = x_pred + K * innov
        P = (np.eye(2) - np.outer(K, H.ravel())) @ P_pred
    preds = np.zeros(horizon, dtype=np.float64)
    for h in range(1, horizon + 1):
        preds[h - 1] = x[0] + h * x[1]
    return preds


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.abs(y_true) + np.abs(y_pred) + 1e-9
    return float(100.0 * np.mean(2.0 * np.abs(y_true - y_pred) / denom))


def mase(y_train: np.ndarray, y_true: np.ndarray, y_pred: np.ndarray, period: int = 12) -> float:
    scale = float(np.mean(np.abs(y_train[period:] - y_train[:-period]))) + 1e-9
    return float(np.mean(np.abs(y_true - y_pred)) / scale)


def generate_ts_regime(regime: str, n_total: int = 144, period: int = 12, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n_total, dtype=np.float64)
    if regime == "linear_trend":
        y = 20.0 + 0.35 * t + rng.normal(0.0, 0.8, n_total)
    elif regime == "additive_seasonal":
        seas = 6.0 * np.sin(2.0 * np.pi * t / period) + 2.5 * np.cos(4.0 * np.pi * t / period)
        y = 30.0 + 0.25 * t + seas + rng.normal(0.0, 0.8, n_total)
    elif regime == "ar_damped":
        y = np.zeros(n_total, dtype=np.float64)
        y[0], y[1] = 20.0, 20.5
        for i in range(2, n_total):
            y[i] = 4.0 + 1.15 * y[i - 1] - 0.35 * y[i - 2] + rng.normal(0.0, 0.9)
    elif regime == "level_shift_break":
        seas = 4.0 * np.sin(2.0 * np.pi * t / period)
        shift = np.where(t >= 90, 14.0, 0.0)
        y = 25.0 + 0.15 * t + seas + shift + rng.normal(0.0, 0.8, n_total)
    else:
        raise ValueError(regime)
    return y
