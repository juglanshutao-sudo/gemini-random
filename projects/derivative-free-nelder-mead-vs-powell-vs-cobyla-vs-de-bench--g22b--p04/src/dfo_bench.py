"""Derivative-Free Optimization V2: strict fev budget, multi-start local solvers, true noiseless evaluation."""
import numpy as np
from scipy.optimize import minimize, differential_evolution

def rosenbrock(x: np.ndarray) -> float:
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2 + (1.0 - x[:-1]) ** 2))

def rastrigin(x: np.ndarray) -> float:
    d = len(x)
    return float(10.0 * d + np.sum(x ** 2 - 10.0 * np.cos(2.0 * np.pi * x)))

def sphere_true(x: np.ndarray) -> float:
    return float(np.sum((x - 0.5) ** 2))

def sphere_noisy(x: np.ndarray, noise_std: float = 1e-3, rng: np.random.Generator | None = None) -> float:
    n = float(rng.normal(0.0, noise_std)) if rng is not None else 0.0
    return sphere_true(x) + n

def run_dfo_solver(method: str, func, true_func, dim: int, maxfev: int, seed: int, multistart: bool = False) -> dict:
    rng = np.random.default_rng(seed)
    count = {"n": 0, "best_x": None, "best_noisy": float("inf")}

    def wrapped(x):
        count["n"] += 1
        val = float(func(x))
        if val < count["best_noisy"]:
            count["best_noisy"] = val
            count["best_x"] = np.array(x, dtype=float)
        return val

    if method == "Diff-Evol":
        popsize = 8
        maxiter = max(1, maxfev // (popsize * dim) - 1)
        bounds = [(-3.0, 3.0)] * dim
        res = differential_evolution(wrapped, bounds=bounds, popsize=popsize, maxiter=maxiter, seed=seed, polish=False, tol=0.0)
        x_best = np.array(res.x, dtype=float)
    else:
        while count["n"] < maxfev:
            rem = maxfev - count["n"]
            if rem < max(dim + 2, 10):
                break
            x0 = rng.uniform(-2.5, 2.5, size=dim)
            if method == "Nelder-Mead":
                minimize(wrapped, x0, method="Nelder-Mead", options={"maxfev": rem, "xatol": 1e-7, "fatol": 1e-9})
            elif method == "Powell":
                minimize(wrapped, x0, method="Powell", options={"maxfev": rem, "xtol": 1e-7, "ftol": 1e-9})
            elif method == "COBYLA":
                minimize(wrapped, x0, method="COBYLA", options={"maxiter": rem, "tol": 1e-6})
            else:
                raise ValueError(method)
            if not multistart:
                break
        x_best = count["best_x"] if count["best_x"] is not None else np.zeros(dim)

    return {"true_fun": float(true_func(x_best)), "fev": int(count["n"]), "x": x_best.tolist()}
