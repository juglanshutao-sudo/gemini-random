"""Quasi-Monte Carlo vs Monte Carlo high-dimensional integration benchmark."""
from __future__ import annotations

import numpy as np
from scipy.stats import qmc


def sample_points(method: str, n: int, d: int, seed: int) -> np.ndarray:
    """Return n points in [0, 1)^d."""
    if method == "PRNG MC":
        return np.random.default_rng(seed).random((n, d))
    if method == "Latin Hypercube":
        return qmc.LatinHypercube(d=d, seed=seed).random(n)
    if method == "Halton (Scrambled)":
        return qmc.Halton(d=d, scramble=True, seed=seed).random(n)
    if method == "Sobol (Owen)":
        # n must be power of 2 for balance properties
        m = int(round(np.log2(n)))
        assert 2 ** m == n, "Sobol requires power-of-2 n"
        return qmc.Sobol(d=d, scramble=True, seed=seed).random_base2(m)
    raise ValueError(f"Unknown method: {method}")


def eval_integrand(name: str, X: np.ndarray) -> tuple[np.ndarray, float]:
    """Evaluate integrand on [0,1)^d and return (values, exact_integral)."""
    d = X.shape[1]
    if name == "smooth_prod_d5":
        # f(x) = prod_{j=1}^d (1 + 0.5 * (x_j - 0.5)) -> exact integral = 1.0
        # Add smooth oscillatory coupling: prod_j (pi/2 * sin(pi * x_j)) -> exact = 1.0
        vals = np.prod(0.5 * np.pi * np.sin(np.pi * X), axis=1)
        return vals, 1.0
    if name == "genz_corner_d10":
        # f(x) = prod_{j=1}^d (a_j * exp(-a_j * x_j)) / (1 - exp(-a_j)) -> exact = 1.0
        a = np.linspace(0.5, 2.5, d)
        norm = 1.0 - np.exp(-a)
        vals = np.prod((a * np.exp(-a * X)) / norm, axis=1)
        return vals, 1.0
    if name == "discontinuous_d5":
        # Indicator of simplex/ball-like region: 1 if sum(x) <= d/2 -> by symmetry exact = 0.5
        vals = (np.sum(X, axis=1) <= 0.5 * d).astype(np.float64)
        return vals, 0.5
    raise ValueError(f"Unknown integrand: {name}")
