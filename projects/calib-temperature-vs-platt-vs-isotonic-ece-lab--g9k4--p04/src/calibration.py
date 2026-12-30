"""Post-hoc binary classifier calibration: Uncalibrated vs Temperature vs Platt vs Isotonic (PAVA)."""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


def binary_nll(probs: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(probs, 1e-12, 1.0 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def brier_score(probs: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((probs - y) ** 2))


def expected_calibration_error(probs: np.ndarray, y: np.ndarray, n_bins: int = 15) -> float:
    if n_bins < 2:
        raise ValueError("n_bins must be >= 2")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for b in range(n_bins):
        if b == n_bins - 1:
            mask = (probs >= edges[b]) & (probs <= edges[b + 1])
        else:
            mask = (probs >= edges[b]) & (probs < edges[b + 1])
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(probs[mask])) - float(np.mean(y[mask])))
    return float(ece)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    def loss(log_t):
        T = float(np.exp(log_t[0]))
        return binary_nll(sigmoid(logits / T), y)
    res = minimize(loss, x0=[0.0], method="BFGS")
    return float(np.exp(res.x[0]))


def fit_platt(logits: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    def loss(params):
        a, b = params
        return binary_nll(sigmoid(a * logits + b), y) + 1e-4 * (a ** 2 + b ** 2)
    res = minimize(loss, x0=[1.0, 0.0], method="BFGS")
    return float(res.x[0]), float(res.x[1])


def fit_isotonic_pava(scores: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Exact Pool Adjacent Violators Algorithm (PAVA) for non-decreasing calibration."""
    order = np.argsort(scores, kind="mergesort")
    xs = scores[order]
    ys = y[order].astype(float)
    # Blocks: [sum_y, count, x_min, x_max]
    blocks: list[list[float]] = []
    for xi, yi in zip(xs, ys):
        blocks.append([float(yi), 1.0, float(xi), float(xi)])
        while len(blocks) >= 2:
            prev = blocks[-2]
            curr = blocks[-1]
            if (prev[0] / prev[1]) > (curr[0] / curr[1]):
                prev[0] += curr[0]
                prev[1] += curr[1]
                prev[3] = curr[3]
                blocks.pop()
            else:
                break
    knots_x = np.array([0.5 * (b[2] + b[3]) for b in blocks], dtype=float)
    knots_y = np.array([b[0] / b[1] for b in blocks], dtype=float)
    return knots_x, knots_y


def predict_isotonic(knots_x: np.ndarray, knots_y: np.ndarray, scores: np.ndarray) -> np.ndarray:
    return np.interp(scores, knots_x, knots_y, left=knots_y[0], right=knots_y[-1])


def generate_calibration_data(regime: str, n_cal: int, n_test: int = 2000, seed: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n_tot = n_cal + n_test
    z_true = rng.normal(0.0, 1.5, size=n_tot)
    if regime == "overconfident_id":
        p_true = sigmoid(z_true)
        logits = 2.6 * z_true
    elif regime == "shifted_bias":
        p_true = sigmoid(z_true)
        logits = 2.2 * z_true + 1.35
    elif regime == "nonlinear_skew":
        # Non-affine monotone distortion where piecewise-constant Isotonic wins at large N
        p_true = sigmoid(np.sign(z_true) * (np.abs(z_true) ** 0.55) * 1.4)
        logits = 1.8 * z_true + 0.5 * np.tanh(2.5 * z_true)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    y = (rng.random(n_tot) < p_true).astype(float)
    return logits[:n_cal], y[:n_cal], logits[n_cal:], y[n_cal:]
