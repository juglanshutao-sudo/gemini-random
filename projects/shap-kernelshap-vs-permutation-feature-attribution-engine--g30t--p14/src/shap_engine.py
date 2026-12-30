"""Model-Agnostic Feature Attribution Engine: Exact Shapley, KernelSHAP, and Permutation Importance."""
import math
from typing import Callable, Dict, Tuple
import numpy as np


def _coalition_expectation(model_fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, bg: np.ndarray, mask: np.ndarray) -> float:
    batch = bg.copy()
    batch[:, mask] = x[mask]
    return float(np.mean(model_fn(batch)))


def exact_shapley(model_fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, bg: np.ndarray) -> Tuple[float, np.ndarray]:
    """Exact marginal Shapley values via full 2^M coalition enumeration (M <= 12)."""
    x = np.asarray(x, dtype=float)
    bg = np.asarray(bg, dtype=float)
    m = len(x)
    base_val = float(np.mean(model_fn(bg)))
    cache: Dict[int, float] = {}
    for bits in range(1 << m):
        mask = np.array([(bits >> j) & 1 for j in range(m)], dtype=bool)
        cache[bits] = _coalition_expectation(model_fn, x, bg, mask)
    phi = np.zeros(m, dtype=float)
    fact = [math.factorial(k) for k in range(m + 1)]
    for i in range(m):
        bit_i = 1 << i
        for bits in range(1 << m):
            if bits & bit_i:
                continue
            s = bin(bits).count("1")
            w = fact[s] * fact[m - s - 1] / fact[m]
            phi[i] += w * (cache[bits | bit_i] - cache[bits])
    return base_val, phi


def kernel_shap(model_fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, bg: np.ndarray, n_samples: int = 256, seed: int = 42) -> Tuple[float, np.ndarray]:
    """Constrained weighted linear regression KernelSHAP (Lundberg & Lee 2017)."""
    x = np.asarray(x, dtype=float)
    bg = np.asarray(bg, dtype=float)
    m = len(x)
    f0 = float(np.mean(model_fn(bg)))
    fx = float(model_fn(x.reshape(1, -1))[0])

    # Enumerate all proper coalitions if 2^m - 2 <= n_samples, else sample paired coalitions
    if (1 << m) - 2 <= n_samples:
        masks = np.array([[(bits >> j) & 1 for j in range(m)] for bits in range(1, (1 << m) - 1)], dtype=float)
    else:
        rng = np.random.default_rng(seed)
        rows = []
        sizes = np.arange(1, m)
        probs = np.array([(m - 1.0) / (s * (m - s)) for s in sizes], dtype=float)
        probs /= probs.sum()
        for _ in range(n_samples // 2):
            s = int(rng.choice(sizes, p=probs))
            idx = rng.choice(m, size=s, replace=False)
            z = np.zeros(m, dtype=float)
            z[idx] = 1.0
            rows.append(z)
            rows.append(1.0 - z)
        masks = np.array(rows, dtype=float)

    zs = masks.sum(axis=1)
    weights = np.array([(m - 1.0) / (math.comb(m, int(s)) * s * (m - s)) for s in zs], dtype=float)
    y = np.array([_coalition_expectation(model_fn, x, bg, row.astype(bool)) - f0 for row in masks], dtype=float)

    # Exact efficiency constraint sum(phi) = fx - f0 via Lagrangian KKT system
    W = weights[:, None]
    A = (masks * W).T @ masks + 1e-10 * np.eye(m)
    b = (masks * W).T @ y
    ones = np.ones((m, 1))
    kkt = np.block([[A, ones], [ones.T, np.zeros((1, 1))]])
    rhs = np.concatenate([b, [fx - f0]])
    sol = np.linalg.solve(kkt, rhs)
    return f0, sol[:m]


def permutation_importance(model_fn: Callable[[np.ndarray], np.ndarray], X: np.ndarray, y: np.ndarray, n_repeats: int = 10, seed: int = 42) -> np.ndarray:
    """Global Permutation Feature Importance (increase in MSE upon feature shuffling)."""
    rng = np.random.default_rng(seed)
    base_mse = float(np.mean((model_fn(X) - y) ** 2))
    m = X.shape[1]
    imp = np.zeros(m, dtype=float)
    for j in range(m):
        diffs = []
        for _ in range(n_repeats):
            Xp = X.copy()
            Xp[:, j] = rng.permutation(Xp[:, j])
            diffs.append(float(np.mean((model_fn(Xp) - y) ** 2)) - base_mse)
        imp[j] = float(np.mean(diffs))
    return imp
