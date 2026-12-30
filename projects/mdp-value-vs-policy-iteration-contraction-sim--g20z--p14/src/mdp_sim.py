"""Finite-state MDP solvers: Value Iteration, Gauss-Seidel VI, and Howard Policy Iteration (V2)."""
from __future__ import annotations

import numpy as np


def _validate_mdp(P: np.ndarray, R: np.ndarray, gamma: float, tol: float, max_iter: int) -> None:
    if not (0.0 <= gamma < 1.0) or tol <= 0.0 or max_iter < 1:
        raise ValueError("Require 0 <= gamma < 1, tol > 0, max_iter >= 1")
    if P.ndim != 3 or R.ndim != 2 or P.shape[0] != P.shape[2] or P.shape[:2] != R.shape:
        raise ValueError("Shape mismatch between P[S,A,S] and R[S,A]")
    if np.any(P < -1e-12) or not np.allclose(P.sum(axis=2), 1.0, atol=1e-9):
        raise ValueError("Transition tensor P must be non-negative and row-stochastic")


def build_gridworld_mdp(size: int = 6, slip: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    """Build stochastic GridWorld P[s, a, s'] and R[s, a] with 4 actions (U, D, L, R)."""
    if size < 2 or not (0.0 <= slip <= 1.0):
        raise ValueError("Require size >= 2 and 0 <= slip <= 1")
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
            R[s, a] += 1.0 * P[s, a, goal] - 1.0 * P[s, a, hazard]
    return P, R


def _bellman_residual(P: np.ndarray, R: np.ndarray, V: np.ndarray, gamma: float) -> float:
    Q = R + gamma * np.einsum("ijk,k->ij", P, V)
    return float(np.max(np.abs(np.max(Q, axis=1) - V)))


def value_iteration(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, tol: float = 1e-9, max_iter: int = 5000) -> dict:
    _validate_mdp(P, R, gamma, tol, max_iter)
    n_s = P.shape[0]
    V = np.zeros(n_s, dtype=np.float64)
    residuals: list[float] = []
    for it in range(1, max_iter + 1):
        Q = R + gamma * np.einsum("ijk,k->ij", P, V)
        V_new = np.max(Q, axis=1)
        diff = float(np.max(np.abs(V_new - V)))
        residuals.append(diff)
        V = V_new
        if diff < tol:
            return {
                "V": V,
                "policy": np.argmax(Q, axis=1),
                "iters": it,
                "converged": True,
                "bellman_residual": _bellman_residual(P, R, V, gamma),
                "residuals": residuals,
            }
    Q = R + gamma * np.einsum("ijk,k->ij", P, V)
    return {
        "V": V,
        "policy": np.argmax(Q, axis=1),
        "iters": max_iter,
        "converged": False,
        "bellman_residual": _bellman_residual(P, R, V, gamma),
        "residuals": residuals,
    }


def gauss_seidel_vi(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, tol: float = 1e-9, max_iter: int = 5000) -> dict:
    _validate_mdp(P, R, gamma, tol, max_iter)
    n_s = P.shape[0]
    V = np.zeros(n_s, dtype=np.float64)
    residuals: list[float] = []
    for it in range(1, max_iter + 1):
        delta = 0.0
        for s in range(n_s):
            v_old = V[s]
            V[s] = float(np.max(R[s] + gamma * (P[s] @ V)))
            delta = max(delta, abs(V[s] - v_old))
        residuals.append(delta)
        if delta < tol:
            Q = R + gamma * np.einsum("ijk,k->ij", P, V)
            return {
                "V": V,
                "policy": np.argmax(Q, axis=1),
                "iters": it,
                "converged": True,
                "bellman_residual": _bellman_residual(P, R, V, gamma),
                "residuals": residuals,
            }
    Q = R + gamma * np.einsum("ijk,k->ij", P, V)
    return {
        "V": V,
        "policy": np.argmax(Q, axis=1),
        "iters": max_iter,
        "converged": False,
        "bellman_residual": _bellman_residual(P, R, V, gamma),
        "residuals": residuals,
    }


def policy_iteration(P: np.ndarray, R: np.ndarray, gamma: float = 0.95, max_iter: int = 500, tol: float = 1e-12) -> dict:
    _validate_mdp(P, R, gamma, tol, max_iter)
    n_s = P.shape[0]
    pi = np.zeros(n_s, dtype=np.int64)
    I = np.eye(n_s, dtype=np.float64)
    V = np.zeros(n_s, dtype=np.float64)
    for it in range(1, max_iter + 1):
        P_pi = P[np.arange(n_s), pi]
        R_pi = R[np.arange(n_s), pi]
        V = np.linalg.solve(I - gamma * P_pi, R_pi)
        Q = R + gamma * np.einsum("ijk,k->ij", P, V)
        best_a = np.argmax(Q, axis=1)
        cur_q = Q[np.arange(n_s), pi]
        best_q = Q[np.arange(n_s), best_a]
        # Strict improvement tie-breaking prevents cycling on equal-Q ties
        pi_new = np.where(best_q > cur_q + tol, best_a, pi)
        if np.array_equal(pi_new, pi):
            return {
                "V": V,
                "policy": pi,
                "iters": it,
                "converged": True,
                "bellman_residual": _bellman_residual(P, R, V, gamma),
            }
        pi = pi_new
    return {
        "V": V,
        "policy": pi,
        "iters": max_iter,
        "converged": False,
        "bellman_residual": _bellman_residual(P, R, V, gamma),
    }
