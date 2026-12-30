"""Tabular TD(0) / TD(lambda) eligibility traces vs Monte Carlo on Random Walk (V2)."""

from __future__ import annotations

import numpy as np


def random_walk_true_values(n_states: int = 5) -> np.ndarray:
    return np.array([(i + 1) / (n_states + 1) for i in range(n_states)], dtype=np.float64)


def generate_random_walk_episode(n_states: int, rng: np.random.Generator) -> list[tuple[int, float]]:
    s = n_states // 2
    ep = []
    while True:
        step = -1 if rng.random() < 0.5 else 1
        ns = s + step
        if ns < 0:
            ep.append((s, 0.0))
            break
        if ns >= n_states:
            ep.append((s, 1.0))
            break
        ep.append((s, 0.0))
        s = ns
    return ep


def run_td_lambda_on_episodes(
    episodes_data: list[list[tuple[int, float]]],
    n_states: int = 5,
    lam: float = 0.5,
    alpha: float = 0.05,
    gamma: float = 1.0,
    replacing: bool = False,
    offline: bool = False,
) -> np.ndarray:
    if not (0.0 <= lam <= 1.0) or not (0.0 <= gamma <= 1.0) or alpha <= 0.0:
        raise ValueError("Require 0<=lam<=1, 0<=gamma<=1, alpha>0")
    V = np.full(n_states, 0.5, dtype=np.float64)
    for ep in episodes_data:
        e = np.zeros(n_states, dtype=np.float64)
        dV = np.zeros(n_states, dtype=np.float64)
        for t, (s, r) in enumerate(ep):
            v_next = 0.0 if t == len(ep) - 1 else V[ep[t + 1][0]]
            delta = r + gamma * v_next - V[s]
            e *= gamma * lam
            if replacing:
                e[s] = 1.0
            else:
                e[s] += 1.0
            if offline:
                dV += alpha * delta * e
            else:
                V += alpha * delta * e
        if offline:
            V += dV
    return V


def run_td_lambda(
    n_states: int = 5, lam: float = 0.5, alpha: float = 0.05, gamma: float = 1.0,
    episodes: int = 200, replacing: bool = False, offline: bool = False, seed: int = 0,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    eps = [generate_random_walk_episode(n_states, rng) for _ in range(episodes)]
    return run_td_lambda_on_episodes(eps, n_states=n_states, lam=lam, alpha=alpha, gamma=gamma, replacing=replacing, offline=offline)


def run_mc_on_episodes(episodes_data: list[list[tuple[int, float]]], n_states: int = 5, alpha: float = 0.03, gamma: float = 1.0, offline: bool = False) -> np.ndarray:
    V = np.full(n_states, 0.5, dtype=np.float64)
    for ep in episodes_data:
        G = 0.0
        returns = [0.0] * len(ep)
        for t in range(len(ep) - 1, -1, -1):
            G = ep[t][1] + gamma * G
            returns[t] = G
        dV = np.zeros(n_states, dtype=np.float64)
        for (s, _), Gt in zip(ep, returns):
            if offline:
                dV[s] += alpha * (Gt - V[s])
            else:
                V[s] += alpha * (Gt - V[s])
        if offline:
            V += dV
    return V


def run_mc_prediction(n_states: int = 5, alpha: float = 0.03, gamma: float = 1.0, episodes: int = 200, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    eps = [generate_random_walk_episode(n_states, rng) for _ in range(episodes)]
    return run_mc_on_episodes(eps, n_states=n_states, alpha=alpha, gamma=gamma, offline=False)
