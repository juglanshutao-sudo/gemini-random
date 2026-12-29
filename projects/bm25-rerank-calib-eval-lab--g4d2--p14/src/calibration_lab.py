"""IR Score Calibration Lab: Platt Scaling, Temperature Scaling, ECE, Brier Score & Disjoint Split Eval."""
from __future__ import annotations
import json
import math
import pathlib
import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))


def brier_score(probs: np.ndarray, labels: np.ndarray) -> float:
    return float(np.mean((probs - labels) ** 2))


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(probs)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (probs >= lo) & (probs <= hi if i == n_bins - 1 else probs < hi)
        if np.any(mask):
            acc = float(np.mean(labels[mask]))
            conf = float(np.mean(probs[mask]))
            ece += (int(np.sum(mask)) / n) * abs(acc - conf)
    return float(ece)


def fit_platt_scaling(logits: np.ndarray, labels: np.ndarray, steps: int = 400, lr: float = 0.1) -> tuple[float, float]:
    """Fit logistic calibration p = sigmoid(a * s + b) on disjoint calibration split."""
    a, b = 1.0, 0.0
    n = len(logits)
    for _ in range(steps):
        p = sigmoid(a * logits + b)
        diff = p - labels
        ga = float(np.dot(diff, logits) / n) + 1e-4 * a
        gb = float(np.mean(diff))
        a -= lr * ga
        b -= lr * gb
    return a, b


def fit_temperature_scaling(logits: np.ndarray, labels: np.ndarray) -> float:
    """1D grid + golden-section search for optimal temperature T > 0 minimizing NLL."""
    def nll(T: float) -> float:
        p = np.clip(sigmoid(logits / T), 1e-7, 1.0 - 1e-7)
        return float(-np.mean(labels * np.log(p) + (1.0 - labels) * np.log(1.0 - p)))

    best_T, best_v = 1.0, nll(1.0)
    for T in np.geomspace(0.15, 10.0, 120):
        v = nll(float(T))
        if v < best_v:
            best_T, best_v = float(T), v
    return best_T


def run_benchmark(seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    # Synthetic overconfident cross-encoder logits (true scale 0.45, bias -0.6)
    n_cal, n_test = 600, 1000
    def gen(n):
        logits = rng.normal(0.4, 2.8, size=n)
        true_p = sigmoid(0.45 * logits - 0.6)
        y = (rng.random(n) < true_p).astype(float)
        return logits, y

    cal_s, cal_y = gen(n_cal)
    test_s, test_y = gen(n_test)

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
