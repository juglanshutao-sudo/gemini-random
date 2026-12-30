"""Quasi-Monte Carlo vs Monte Carlo high-dimensional integration benchmark (V2)."""
from __future__ import annotations

import numpy as np
from scipy.stats import qmc


def sample_points(method: str, n: int, d: int, seed: int | np.random.SeedSequence) -> np.ndarray:
    """Return n points in [0, 1)^d."""
    if n <= 0 or d <= 0:
        raise ValueError("n and d must be positive integers")
    rng = np.random.default_rng(seed)
    if method == "PRNG MC":
        return rng.random((n, d))
    if method == "Latin Hypercube":
        return qmc.LatinHypercube(d=d, seed=rng).random(n)
    if method == "Halton (Scrambled)":
        return qmc.Halton(d=d, scramble=True, seed=rng).random(n)
    if method == "Sobol (Owen)":
        if (n & (n - 1)) != 0:
            raise ValueError("Sobol requires power-of-2 n >= 1")
        m = n.bit_length() - 1
        return qmc.Sobol(d=d, scramble=True, seed=rng).random_base2(m)
    raise ValueError(f"Unknown method: {method}")


def eval_integrand(name: str, X: np.ndarray) -> tuple[np.ndarray, float]:
    """Evaluate integrand on [0,1)^d and return (values, exact_integral)."""
    d = X.shape[1]
    if name == "smooth_prod_d5":
        # f(x) = prod_j (pi/2 * sin(pi * x_j)), exact integral = 1.0
        vals = np.prod(0.5 * np.pi * np.sin(np.pi * X), axis=1)
        return vals, 1.0
    if name == "genz_corner_d10":
        # Log-sum-exp stabilized exponential product, exact integral = 1.0
        a = np.linspace(0.5, 2.5, d)
        log_norm = np.log(1.0 - np.exp(-a))
        log_vals = np.sum(np.log(a) - a * X - log_norm, axis=1)
        return np.exp(log_vals), 1.0
    if name == "discontinuous_d5":
        # Indicator 1[sum(x) <= d/2], exact integral = 0.5 by symmetry
        vals = (np.sum(X, axis=1) <= 0.5 * d).astype(np.float64)
        return vals, 0.5
    raise ValueError(f"Unknown integrand: {name}")
