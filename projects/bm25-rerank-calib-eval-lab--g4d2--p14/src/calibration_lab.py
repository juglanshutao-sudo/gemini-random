"""IR Score Calibration Lab (V2): Validated inputs, L2-regularized Platt, true golden-section temperature scaling."""
from __future__ import annotations
import json
import math
import pathlib
import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))


def _validate_pair(a, b, check_prob: bool = False) -> tuple[np.ndarray, np.ndarray]:
    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    if xa.size == 0 or xa.shape != xb.shape:
        raise ValueError("Inputs must be non-empty arrays of identical shape")
    if check_prob and (np.any(xa < 0.0) or np.any(xa > 1.0)):
        raise ValueError("Probabilities must lie in [0.0, 1.0]")
    return xa, xb


def brier_score(probs: np.ndarray, labels: np.ndarray) -> float:
    p, y = _validate_pair(probs, labels, check_prob=True)
    return float(np.mean((p - y) ** 2))


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    if n_bins < 1:
        raise ValueError("n_bins must be >= 1")
    p, y = _validate_pair(probs, labels, check_prob=True)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(p)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if np.any(mask):
            ece += (int(np.sum(mask)) / n) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))
    return float(ece)


def fit_platt_scaling(logits: np.ndarray, labels: np.ndarray, steps: int = 400, lr: float = 0.1, l2: float = 1e-3) -> tuple[float, float]:
    s, y = _validate_pair(logits, labels, check_prob=False)
    a, b = 1.0, 0.0
    n = len(s)
    for _ in range(steps):
        p = sigmoid(a * s + b)
        diff = p - y
        a -= lr * (float(np.dot(diff, s) / n) + l2 * a)
        b -= lr * (float(np.mean(diff)) + l2 * b)
    return a, b


def fit_temperature_scaling(logits: np.ndarray, labels: np.ndarray) -> float:
    """Coarse log-grid + golden-section refinement for optimal temperature T > 0."""
    s, y = _validate_pair(logits, labels, check_prob=False)

    def nll(T: float) -> float:
        p = np.clip(sigmoid(s / T), 1e-7, 1.0 - 1e-7)
        return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))

    grid = np.geomspace(0.15, 10.0, 60)
    vals = [nll(float(t)) for t in grid]
    idx = int(np.argmin(vals))
    lo = float(grid[max(0, idx - 1)])
    hi = float(grid[min(len(grid) - 1, idx + 1)])
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(25):
        c = hi - phi * (hi - lo)
        d = lo + phi * (hi - lo)
        if nll(c) < nll(d):
            hi = d
        else:
            lo = c
    return 0.5 * (lo + hi)


def run_benchmark(seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    def gen(n):
        logits = rng.normal(0.4, 2.8, size=n)
        y = (rng.random(n) < sigmoid(0.45 * logits - 0.6)).astype(float)
        return logits, y
    cal_s, cal_y = gen(600)
    test_s, test_y = gen(1000)
    raw_p = sigmoid(test_s)
    T = fit_temperature_scaling(cal_s, cal_y)
    temp_p = sigmoid(test_s / T)
    a, b = fit_platt_scaling(cal_s, cal_y)
    platt_p = sigmoid(a * test_s + b)
    res = {
        "fitted_temperature": round(T, 4),
        "fitted_platt": {"a": round(a, 4), "b": round(b, 4)},
        "methods": {
            "raw_sigmoid": {"brier": round(brier_score(raw_p, test_y), 5), "ece": round(expected_calibration_error(raw_p, test_y), 5)},
            "temperature_scaling": {"brier": round(brier_score(temp_p, test_y), 5), "ece": round(expected_calibration_error(temp_p, test_y), 5)},
            "platt_scaling": {"brier": round(brier_score(platt_p, test_y), 5), "ece": round(expected_calibration_error(platt_p, test_y), 5)},
        },
    }
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
