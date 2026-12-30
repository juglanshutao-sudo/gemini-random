"""Finite-state MDP solvers: Value Iteration, Gauss-Seidel VI, and Howard Policy Iteration."""
from __future__ import annotations

import numpy as np


def build_gridworld_mdp(size: int = 6, slip: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    """Build stochastic GridWorld P[s, a, s'] and R[s, a] with 4 actions (U, D, L, R)."""
    n_s = size * size
    n_a = 4
    P = np.zeros((n_s, n_a, n_s), dtype=np.float64)
    R = np.full((n_s, n_a), -0.04, dtype=np.float64)
    goal = n_s - 1
    hazard = (size // 2) * size + (size // 2)
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    perp = {0: (2, 3), 1: (2, 3), 2: (0, 1), 3: (0, 1)}

    def step(r: int, c: int, a: int) -> int:
        dr, dc = dirs[a]
        nr = min(max(r + dr, 0), size - 1)
        nc = min(max(c + dc, 0), size - 1)
        return nr * size + nc

    for s in range(n_s):
        if s == goal:
            P[s, :, goal] = 1.0
            R[s, :] = 0.0
            continue
        r, c = divmod(s, size)
        for a in range(n_a):
            P[s, a, step(r, c, a)] += 1.0 - slip
            for pa in perp[a]:
                P[s, a, step(r, c, pa)] += slip * 0.5
            # Expected transition reward
            R[s, a] += 1.0 * P[s, a, goal] - 1.0 * P[s, a, hazard]
    return P, R


def value_iteration(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, tol: float = 1e-9, max_iter: int = 5000) -> dict:
    n_s = P.shape[0]
    V = np.zeros(n_s, dtype=np.float64)
    for it in range(1, max_iter + 1):
        Q = R + gamma * np.einsum("ijk,k->ij", P, V)
        V_new = np.max(Q, axis=1)
        if float(np.max(np.abs(V_new - V))) < tol:
            return {"V": V_new, "policy": np.argmax(Q, axis=1), "iters": it}
        V = V_new
    return {"V": V, "policy": np.argmax(R + gamma * np.einsum("ijk,k->ij", P, V), axis=1), "iters": max_iter}


def gauss_seidel_vi(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, tol: float = 1e-9, max_iter: int = 5000) -> dict:
    n_s = P.shape[0]
    V = np.zeros(n_s, dtype=np.float64)
    for it in range(1, max_iter + 1):
        delta = 0.0
        for s in range(n_s):
            v_old = V[s]
            V[s] = float(np.max(R[s] + gamma * (P[s] @ V)))
            delta = max(delta, abs(V[s] - v_old))
        if delta < tol:
            Q = R + gamma * np.einsum("ijk,k->ij", P, V)
            return {"V": V, "policy": np.argmax(Q, axis=1), "iters": it}
    Q = R + gamma * np.einsum("ijk,k->ij", P, V)
    return {"V": V, "policy": np.argmax(Q, axis=1), "iters": max_iter}


def policy_iteration(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, max_iter: int = 500) -> dict:
    n_s = P.shape[0]
    pi = np.zeros(n_s, dtype=np.int64)
    I = np.eye(n_s, dtype=np.float64)
    for it in range(1, max_iter + 1):
        P_pi = P[np.arange(n_s), pi]
        R_pi = R[np.arange(n_s), pi]
        V = np.linalg.solve(I - gamma * P_pi, R_pi)
        Q = R + gamma * np.einsum("ijk,k->ij", P, V)
        best_a = np.argmax(Q, axis=1)
        pi_new = np.where(Q[np.arange(n_s), best_a] > Q[np.arange(n_s), pi] + 1e-12, best_a, pi)
        if np.array_equal(pi_new, pi):
            return {"V": V, "policy": pi, "iters": it}
        pi = pi_new
    return {"V": V, "policy": pi, "iters": max_iter}
