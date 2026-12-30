"""Discrete Hidden Markov Model Baum-Welch EM in Log-Space."""
from __future__ import annotations

from typing import List, Tuple
import numpy as np


def _logsumexp(a: np.ndarray, axis: int | None = None) -> np.ndarray:
    m = np.max(a, axis=axis, keepdims=True)
    m_safe = np.where(np.isfinite(m), m, 0.0)
    res = m_safe + np.log(np.sum(np.exp(a - m_safe), axis=axis, keepdims=True))
    return np.squeeze(res, axis=axis) if axis is not None else float(res)


class LogSpaceHMM:
    def __init__(self, n_states: int, n_obs: int, seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.K = n_states
        self.M = n_obs
        self.log_pi = np.log(rng.dirichlet(np.ones(n_states)))
        self.log_A = np.log(rng.dirichlet(np.ones(n_states), size=n_states))
        self.log_B = np.log(rng.dirichlet(np.ones(n_obs), size=n_states))

    def forward_backward(self, obs: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
        T = len(obs)
        alpha = np.full((T, self.K), -np.inf)
        alpha[0] = self.log_pi + self.log_B[:, obs[0]]
        for t in range(1, T):
            alpha[t] = _logsumexp(alpha[t - 1][:, None] + self.log_A, axis=0) + self.log_B[:, obs[t]]
        ll = float(_logsumexp(alpha[-1], axis=0))

        beta = np.zeros((T, self.K))
        for t in range(T - 2, -1, -1):
            beta[t] = _logsumexp(self.log_A + self.log_B[:, obs[t + 1]][None, :] + beta[t + 1][None, :], axis=1)
        return alpha, beta, ll

    def fit(self, sequences: List[np.ndarray], max_iter: int = 30, tol: float = 1e-6) -> List[float]:
        history: List[float] = []
        eps = 1e-12
        for _ in range(max_iter):
            pi_acc = np.full(self.K, eps)
            A_acc = np.full((self.K, self.K), eps)
            B_acc = np.full((self.K, self.M), eps)
            total_ll = 0.0

            for obs in sequences:
                alpha, beta, ll = self.forward_backward(obs)
                total_ll += ll
                log_gamma = alpha + beta - ll
                gamma = np.exp(log_gamma)
                pi_acc += gamma[0]
                for t in range(len(obs)):
                    B_acc[:, obs[t]] += gamma[t]
                for t in range(len(obs) - 1):
                    log_xi = alpha[t][:, None] + self.log_A + self.log_B[:, obs[t + 1]][None, :] + beta[t + 1][None, :] - ll
                    A_acc += np.exp(log_xi)

            self.log_pi = np.log(pi_acc / np.sum(pi_acc))
            self.log_A = np.log(A_acc / np.sum(A_acc, axis=1, keepdims=True))
            self.log_B = np.log(B_acc / np.sum(B_acc, axis=1, keepdims=True))
            history.append(total_ll)
            if len(history) >= 2 and abs(history[-1] - history[-2]) < tol:
                break
        return history
