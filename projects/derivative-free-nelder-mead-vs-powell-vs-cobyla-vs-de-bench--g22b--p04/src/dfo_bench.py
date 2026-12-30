"""Derivative-free optimization benchmark: Nelder-Mead, Powell, COBYLA, Differential Evolution."""

from __future__ import annotations

import numpy as np
from scipy.optimize import differential_evolution, minimize


def rosenbrock(x: np.ndarray) -> float:
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2 + (1.0 - x[:-1]) ** 2))


def rastrigin(x: np.ndarray) -> float:
    d = len(x)
    return float(10.0 * d + np.sum(x * x - 10.0 * np.cos(2.0 * np.pi * x)))


def sphere_noisy(x: np.ndarray, noise_std: float = 1e-3, rng=None) -> float:
    val = float(np.sum((x - 0.5) ** 2))
    if rng is not None and noise_std > 0:
        val += float(rng.normal(0.0, noise_std))
    return val


def run_dfo_solver(method: str, obj_fn, dim: int, seed: int = 0, maxfev: int = 3000) -> dict:
    rng = np.random.default_rng(seed)
    x0 = rng.uniform(-2.5, 2.5, size=dim)
    count = [0]

    def wrapped(x):
        count[0] += 1
        return obj_fn(np.asarray(x, dtype=np.float64))

    if method == "Nelder-Mead":
        res = minimize(wrapped, x0, method="Nelder-Mead", options={"maxfev": maxfev, "xatol": 1e-6, "fatol": 1e-6})
    elif method == "Powell":
        res = minimize(wrapped, x0, method="Powell", options={"maxfev": maxfev, "xtol": 1e-6, "ftol": 1e-6})
    elif method == "COBYLA":
        res = minimize(wrapped, x0, method="COBYLA", options={"maxiter": maxfev, "tol": 1e-6})
    elif method == "Diff-Evol":
        bounds = [(-3.0, 3.0)] * dim
        popsize = 8
        maxiter = max(10, maxfev // (popsize * dim) - 1)
        res = differential_evolution(wrapped, bounds, seed=seed, popsize=popsize, maxiter=maxiter, polish=False, tol=1e-6)
    else:
        raise ValueError(f"Unknown method: {method}")
    return {"fun": float(res.fun), "fev": int(count[0]), "x": res.x.tolist()}
