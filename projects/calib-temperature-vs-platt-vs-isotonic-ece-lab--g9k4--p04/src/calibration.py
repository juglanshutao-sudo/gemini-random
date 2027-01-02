"""Post-hoc binary classifier calibration (V2): exact BCE, tie-safe flat PAVA with Laplace smoothing."""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(np.asarray(z, dtype=float), -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


def _validate_pair(a: np.ndarray, b: np.ndarray):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.size == 0 or a.shape != b.shape or not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        raise ValueError("Inputs must be non-empty, equal-shape, finite arrays")
    return a, b


def binary_nll_from_logits(z: np.ndarray, y: np.ndarray) -> float:
    z, y = _validate_pair(z, y)
    return float(np.mean(np.maximum(z, 0.0) - z * y + np.log1p(np.exp(-np.abs(z)))))


def binary_nll(probs: np.ndarray, y: np.ndarray) -> float:
    probs, y = _validate_pair(probs, y)
    p = np.clip(probs, 1e-12, 1.0 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def brier_score(probs: np.ndarray, y: np.ndarray) -> float:
    probs, y = _validate_pair(probs, y)
    return float(np.mean((probs - y) ** 2))


def expected_calibration_error(probs: np.ndarray, y: np.ndarray, n_bins: int = 15) -> float:
    probs, y = _validate_pair(probs, y)
    if n_bins < 2:
        raise ValueError("n_bins must be >= 2")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for b in range(n_bins):
        mask = (probs >= edges[b]) & (probs <= edges[b + 1] if b == n_bins - 1 else probs < edges[b + 1])
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(probs[mask])) - float(np.mean(y[mask])))
    return float(ece)


def adaptive_ece(probs: np.ndarray, y: np.ndarray, n_bins: int = 15) -> float:
    """Equal-mass (adaptive) ECE avoiding sparse-bin bias."""
    probs, y = _validate_pair(probs, y)
    order = np.argsort(probs)
    ps, ys = probs[order], y[order]
    bins = np.array_split(np.arange(len(y)), n_bins)
    return float(sum((len(idx) / len(y)) * abs(float(np.mean(ps[idx])) - float(np.mean(ys[idx]))) for idx in bins if len(idx) > 0))


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    logits, y = _validate_pair(logits, y)
    def loss(log_t):
        T = float(np.exp(log_t[0]))
        return binary_nll_from_logits(logits / T, y)
    res = minimize(loss, x0=[0.0], method="L-BFGS-B", bounds=[(-5.0, 5.0)])
    return float(np.exp(res.x[0]))


def fit_platt(logits: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    logits, y = _validate_pair(logits, y)
    def loss(params):
        a, b = params
        return binary_nll_from_logits(a * logits + b, y) + 1e-4 * ((a - 1.0) ** 2 + b ** 2)
    res = minimize(loss, x0=[1.0, 0.0], method="L-BFGS-B", bounds=[(-10.0, 10.0), (-10.0, 10.0)])
    return float(res.x[0]), float(res.x[1])


def fit_isotonic_pava(scores: np.ndarray, y: np.ndarray, laplace_alpha: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Tie-safe exact PAVA storing flat block endpoints + Laplace tail smoothing to prevent 0/1 NLL blowup."""
    scores, y = _validate_pair(scores, y)
    order = np.argsort(scores, kind="mergesort")
    xs = scores[order]
    ys = y[order]

    # Pre-aggregate tied x values into single initial blocks
    blocks: list[list[float]] = []
    for xi, yi in zip(xs, ys):
        if blocks and blocks[-1][3] == float(xi):
            blocks[-1][0] += float(yi)
            blocks[-1][1] += 1.0
        else:
            blocks.append([float(yi), 1.0, float(xi), float(xi)])
        while len(blocks) >= 2:
            prev, curr = blocks[-2], blocks[-1]
            if (prev[0] / prev[1]) > (curr[0] / curr[1]):
                prev[0] += curr[0]; prev[1] += curr[1]; prev[3] = curr[3]
                blocks.pop()
            else:
                break

    # Store both endpoints (x_min, x_max) per block so blocks remain piecewise flat
    kx, ky = [], []
    for s_y, cnt, xmin, xmax in blocks:
        val = (s_y + laplace_alpha) / (cnt + 2.0 * laplace_alpha)
        kx.append(xmin); ky.append(val)
        if xmax > xmin:
            kx.append(xmax); ky.append(val)
    return np.asarray(kx, dtype=float), np.asarray(ky, dtype=float)


def predict_isotonic(knots_x: np.ndarray, knots_y: np.ndarray, scores: np.ndarray) -> np.ndarray:
    scores = np.asarray(scores, dtype=float)
    return np.interp(scores, knots_x, knots_y, left=knots_y[0], right=knots_y[-1])


def generate_split_data(regime: str, n_cal: int, n_test: int = 2000, cal_seed: int = 0, test_seed: int = 999) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Independent calibration & fixed held-out test streams so n_cal ablations share identical test sets."""
    if n_cal < 2 or n_test < 2:
        raise ValueError("n_cal and n_test must be >= 2")

    def _draw(n: int, seed: int):
        rng = np.random.default_rng(seed)
        z_true = rng.normal(0.0, 1.5, size=n)
        if regime == "overconfident_id":
            p_true = sigmoid(z_true); logits = 2.6 * z_true
        elif regime == "shifted_bias":
            p_true = sigmoid(z_true); logits = 2.2 * z_true + 1.35
        elif regime == "nonlinear_skew":
            p_true = sigmoid(np.sign(z_true) * (np.abs(z_true) ** 0.45) * 1.65)
            logits = 1.8 * z_true + 0.65 * np.tanh(3.0 * z_true)
        else:
            raise ValueError(f"Unknown regime: {regime}")
        y = (rng.random(n) < p_true).astype(float)
        return logits, y

    lc, yc = _draw(n_cal, cal_seed)
    lt, yt = _draw(n_test, test_seed)
    return lc, yc, lt, yt
