"""Exact Gaussian Process Surrogate & Bayesian Optimization Acquisition Functions."""
from __future__ import annotations

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import norm


class ExactGP:
    """RBF kernel Exact GP with Cholesky solve."""

    def __init__(self, lengthscale: float = 0.25, signal_var: float = 1.0, noise_var: float = 1e-4) -> None:
        self.lengthscale = lengthscale
        self.signal_var = signal_var
        self.noise_var = noise_var
        self.X = None
        self.y = None
        self.y_mean = 0.0
        self.y_std = 1.0
        self.L = None
        self.alpha = None

    def _kernel(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        sq = np.sum((A[:, None, :] - B[None, :, :]) ** 2, axis=-1)
        return self.signal_var * np.exp(-0.5 * sq / (self.lengthscale ** 2))

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        self.X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        self.y_mean = float(np.mean(y))
        self.y_std = float(np.std(y))
        if self.y_std < 1e-12:
            self.y_std = 1.0
        yn = (y - self.y_mean) / self.y_std
        K = self._kernel(self.X, self.X) + (self.noise_var + 1e-6) * np.eye(len(self.X))
        self.L = cho_factor(K, lower=True)
        self.alpha = cho_solve(self.L, yn)

    def predict(self, Xq: np.ndarray, return_cov: bool = False):
        Xq = np.asarray(Xq, dtype=np.float64)
        K_s = self._kernel(Xq, self.X)
        mu_n = K_s @ self.alpha
        v = cho_solve(self.L, K_s.T)
        mu = mu_n * self.y_std + self.y_mean
        if return_cov:
            K_ss = self._kernel(Xq, Xq) + 1e-8 * np.eye(len(Xq))
            cov = (K_ss - K_s @ v) * (self.y_std ** 2)
            cov = 0.5 * (cov + cov.T)
            return mu, cov
        var_n = np.maximum(self.signal_var - np.sum(K_s * v.T, axis=1), 1e-12)
        std = np.sqrt(var_n) * self.y_std
        return mu, std


def acquire_ei(mu: np.ndarray, std: np.ndarray, y_best: float, xi: float = 0.01) -> np.ndarray:
    """Expected Improvement for minimization (lower y is better)."""
    imp = y_best - mu - xi
    z = imp / np.maximum(std, 1e-12)
    return np.where(std > 1e-12, imp * norm.cdf(z) + std * norm.pdf(z), 0.0)


def acquire_pi(mu: np.ndarray, std: np.ndarray, y_best: float, xi: float = 0.01) -> np.ndarray:
    """Probability of Improvement for minimization."""
    z = (y_best - mu - xi) / np.maximum(std, 1e-12)
    return norm.cdf(z)


def acquire_ucb(mu: np.ndarray, std: np.ndarray, beta: float = 2.0) -> np.ndarray:
    """Lower Confidence Bound (negated for maximization) for minimization."""
    return -(mu - np.sqrt(beta) * std)


def acquire_thompson(gp: ExactGP, X_cand: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Joint posterior sample drawn on candidate set (negated for minimization)."""
    mu, cov = gp.predict(X_cand, return_cov=True)
    evals, evecs = np.linalg.eigh(cov)
    evals = np.maximum(evals, 1e-10)
    sample = mu + evecs @ (np.sqrt(evals) * rng.standard_normal(len(mu)))
    return -sample
