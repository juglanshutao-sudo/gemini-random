"""Sutton (1988) Random-Walk MRP: Exact True Values, Monte Carlo, TD(0), and Backward-View TD(lambda)."""
from __future__ import annotations

import numpy as np


def random_walk_true_values(n_states: int = 5) -> np.ndarray:
    """Exact state values for symmetric 1D random walk (left terminal=0, right terminal=1)."""
    return np.arange(1, n_states + 1, dtype=np.float64) / (n_states + 1.0)


def sample_random_walk_episode(n_states: int, rng: np.random.Generator) -> list[tuple[int, float]]:
    s = n_states // 2
    ep: list[tuple[int, float]] = []
    while True:
        step = 1 if rng.random() < 0.5 else -1
        ns = s + step
        if ns < 0:
            ep.append((s, 0.0))
            return ep
        if ns >= n_states:
            ep.append((s, 1.0))
            return ep
        ep.append((s, 0.0))
        s = ns


def run_td_lambda(n_states: int = 5, lam: float = 0.4, alpha: float = 0.1, episodes: int = 100,
                  gamma: float = 1.0, replacing: bool = False, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    V = np.full(n_states, 0.5, dtype=np.float64)
    for _ in range(episodes):
        ep = sample_random_walk_episode(n_states, rng)
        e = np.zeros(n_states, dtype=np.float64)
        for t, (s, r) in enumerate(ep):
            v_next = 0.0 if t == len(ep) - 1 else V[ep[t + 1][0]]
            delta = r + gamma * v_next - V[s]
            e *= gamma * lam
            if replacing:
                e[s] = 1.0
            else:
                e[s] += 1.0
            V += alpha * delta * e
    return V


def run_mc_prediction(n_states: int = 5, alpha: float = 0.05, episodes: int = 100, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    V = np.full(n_states, 0.5, dtype=np.float64)
    for _ in range(episodes):
        ep = sample_random_walk_episode(n_states, rng)
        G = sum(r for _, r in ep)
        for s, _ in ep:
            V[s] += alpha * (G - V[s])
    return V
