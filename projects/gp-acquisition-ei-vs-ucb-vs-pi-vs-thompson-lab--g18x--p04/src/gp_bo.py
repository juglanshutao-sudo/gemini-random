"""Exact Gaussian Process Surrogate & BO Acquisitions (V2 Hardened — Normalized Noise Variance)."""
from __future__ import annotations

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import norm


class ExactGP:
    """RBF kernel Exact GP with standardized target and normalized noise variance."""

    def __init__(self, lengthscale: float = 0.25, signal_var: float = 1.0, noise_var: float = 1e-4) -> None:
        if lengthscale <= 0 or signal_var <= 0 or noise_var < 0:
            raise ValueError("Invalid GP hyperparameters")
        self.lengthscale = float(lengthscale)
        self.signal_var = float(signal_var)
        self.noise_var = float(noise_var)
        self.X = None
        self.y_mean = 0.0
        self.y_std = 1.0
        self.L = None
        self.alpha = None

    def _kernel(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        sq = np.sum((A[:, None, :] - B[None, :, :]) ** 2, axis=-1)
        return self.signal_var * np.exp(-0.5 * sq / (self.lengthscale ** 2))

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or len(X) == 0:
            raise ValueError("X must be 2D (n,d), y must be 1D (n,) with n>0")
        self.X = X
        self.y_mean = float(np.mean(y))
        self.y_std = float(np.std(y))
        if self.y_std < 1e-12:
            self.y_std = 1.0
        yn = (y - self.y_mean) / self.y_std
        # Critical V2 fix: convert raw-space noise_var to standardized y units!
        noise_n = self.noise_var / (self.y_std ** 2)
        K_base = self._kernel(X, X) + noise_n * np.eye(len(X))
        for jitter in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2):
            try:
                self.L = cho_factor(K_base + jitter * np.eye(len(X)), lower=True)
                self.alpha = cho_solve(self.L, yn)
                return
            except np.linalg.LinAlgError:
                continue
        raise np.linalg.LinAlgError("Cholesky failed even with jitter escalation")

    def predict(self, Xq: np.ndarray, return_cov: bool = False):
        Xq = np.asarray(Xq, dtype=np.float64)
        K_s = self._kernel(Xq, self.X)
        mu_n = K_s @ self.alpha
        v = cho_solve(self.L, K_s.T)
        mu = mu_n * self.y_std + self.y_mean
        if return_cov:
            K_ss = self._kernel(Xq, Xq)
            cov = (K_ss - K_s @ v) * (self.y_std ** 2)
            cov = 0.5 * (cov + cov.T)
            return mu, cov
        var_n = np.maximum(self.signal_var - np.sum(K_s * v.T, axis=1), 1e-12)
        return mu, np.sqrt(var_n) * self.y_std


def acquire_ei(mu: np.ndarray, std: np.ndarray, y_best: float, xi: float = 0.01) -> np.ndarray:
    imp = y_best - mu - xi
    z = imp / np.maximum(std, 1e-12)
    return np.where(std > 1e-12, imp * norm.cdf(z) + std * norm.pdf(z), 0.0)


def acquire_pi(mu: np.ndarray, std: np.ndarray, y_best: float, xi: float = 0.01) -> np.ndarray:
    z = (y_best - mu - xi) / np.maximum(std, 1e-12)
    return np.where(std > 1e-12, norm.cdf(z), 0.0)


def acquire_ucb(mu: np.ndarray, std: np.ndarray, beta: float = 2.0) -> np.ndarray:
    return -(mu - np.sqrt(beta) * std)


def acquire_thompson(gp: ExactGP, X_cand: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    mu, cov = gp.predict(X_cand, return_cov=True)
    evals, evecs = np.linalg.eigh(cov)
    max_ev = float(np.max(evals)) if len(evals) else 1.0
    evals = np.maximum(evals, 1e-12 * max(max_ev, 1.0))
    return -(mu + evecs @ (np.sqrt(evals) * rng.standard_normal(len(mu))))
