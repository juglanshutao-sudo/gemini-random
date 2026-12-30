"""Hidden Markov Model: Log-Space Viterbi, Forward-Backward & Baum-Welch EM (V2 validated)."""
from __future__ import annotations

import numpy as np


def _logsumexp(a: np.ndarray, axis: int = -1) -> np.ndarray:
    m = np.max(a, axis=axis, keepdims=True)
    return np.squeeze(m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True)), axis=axis)


def _validate_hmm(obs: list[int] | np.ndarray, pi: np.ndarray, A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    obs_arr = np.asarray(obs)
    pi_arr = np.asarray(pi, dtype=np.float64)
    A_arr = np.asarray(A, dtype=np.float64)
    B_arr = np.asarray(B, dtype=np.float64)
    if obs_arr.ndim != 1 or len(obs_arr) == 0:
        raise ValueError("obs must be a non-empty 1D sequence")
    if pi_arr.ndim != 1 or A_arr.ndim != 2 or B_arr.ndim != 2:
        raise ValueError("Invalid HMM dimensions (pi 1D, A 2D, B 2D)")
    N = len(pi_arr)
    M = B_arr.shape[1]
    if A_arr.shape != (N, N) or B_arr.shape[0] != N or N < 1 or M < 1:
        raise ValueError("Incompatible HMM matrix shapes")
    for name, arr in (("pi", pi_arr), ("A", A_arr), ("B", B_arr)):
        if not np.all(np.isfinite(arr)) or np.any(arr < 0.0):
            raise ValueError(f"{name} must be finite and non-negative")
    if abs(float(np.sum(pi_arr)) - 1.0) > 1e-4:
        raise ValueError("pi must sum to 1.0")
    if np.any(np.abs(np.sum(A_arr, axis=1) - 1.0) > 1e-4):
        raise ValueError("Each row of A must sum to 1.0")
    if np.any(np.abs(np.sum(B_arr, axis=1) - 1.0) > 1e-4):
        raise ValueError("Each row of B must sum to 1.0")
    if not np.issubdtype(obs_arr.dtype, np.integer) or np.any(obs_arr < 0) or np.any(obs_arr >= M):
        raise ValueError(f"obs entries must be integers in [0, {M})")
    return obs_arr.astype(int), pi_arr, A_arr, B_arr


def viterbi_decode(obs: list[int], pi: np.ndarray, A: np.ndarray, B: np.ndarray) -> tuple[list[int], float]:
    obs_arr, pi, A, B = _validate_hmm(obs, pi, A, B)
    T = len(obs_arr)
    N = len(pi)
    log_pi = np.log(np.maximum(pi, 1e-300))
    log_A = np.log(np.maximum(A, 1e-300))
    log_B = np.log(np.maximum(B, 1e-300))

    dp = np.empty((T, N), dtype=np.float64)
    ptr = np.zeros((T, N), dtype=int)
    dp[0] = log_pi + log_B[:, obs_arr[0]]
    for t in range(1, T):
        scores = dp[t - 1][:, None] + log_A
        ptr[t] = np.argmax(scores, axis=0)
        dp[t] = np.max(scores, axis=0) + log_B[:, obs_arr[t]]

    path = [int(np.argmax(dp[-1]))]
    for t in range(T - 1, 0, -1):
        path.append(int(ptr[t, path[-1]]))
    path.reverse()
    return path, float(np.max(dp[-1]))


def forward_backward(obs: list[int], pi: np.ndarray, A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, float]:
    obs_arr, pi, A, B = _validate_hmm(obs, pi, A, B)
    T = len(obs_arr)
    N = len(pi)
    log_pi = np.log(np.maximum(pi, 1e-300))
    log_A = np.log(np.maximum(A, 1e-300))
    log_B = np.log(np.maximum(B, 1e-300))

    log_alpha = np.empty((T, N), dtype=np.float64)
    log_alpha[0] = log_pi + log_B[:, obs_arr[0]]
    for t in range(1, T):
        log_alpha[t] = _logsumexp(log_alpha[t - 1][:, None] + log_A, axis=0) + log_B[:, obs_arr[t]]
    ll = float(_logsumexp(log_alpha[-1], axis=0))

    log_beta = np.zeros((T, N), dtype=np.float64)
    for t in range(T - 2, -1, -1):
        log_beta[t] = _logsumexp(log_A + log_B[:, obs_arr[t + 1]][None, :] + log_beta[t + 1][None, :], axis=1)

    log_gamma = log_alpha + log_beta - ll
    gamma = np.exp(log_gamma)
    gamma /= np.sum(gamma, axis=1, keepdims=True)
    return gamma, ll


def baum_welch(obs: list[int], n_states: int, n_symbols: int, iters: int = 20, seed: int = 0) -> dict:
    obs_arr = np.asarray(obs)
    if obs_arr.ndim != 1 or len(obs_arr) < 2:
        raise ValueError("baum_welch requires a 1D observation sequence of length >= 2")
    if n_states < 1 or n_symbols < 1 or iters < 1:
        raise ValueError("n_states, n_symbols, and iters must be >= 1")
    if not np.issubdtype(obs_arr.dtype, np.integer) or np.any(obs_arr < 0) or np.any(obs_arr >= n_symbols):
        raise ValueError(f"obs entries must be integers in [0, {n_symbols})")

    rng = np.random.default_rng(seed)
    pi = rng.dirichlet(np.ones(n_states))
    A = rng.dirichlet(np.ones(n_states), size=n_states)
    B = rng.dirichlet(np.ones(n_symbols), size=n_states)
    lls = []
    T = len(obs_arr)

    for _ in range(iters):
        log_pi = np.log(np.maximum(pi, 1e-300))
        log_A = np.log(np.maximum(A, 1e-300))
        log_B = np.log(np.maximum(B, 1e-300))

        la = np.empty((T, n_states))
        la[0] = log_pi + log_B[:, obs_arr[0]]
        for t in range(1, T):
            la[t] = _logsumexp(la[t - 1][:, None] + log_A, axis=0) + log_B[:, obs_arr[t]]
        ll = float(_logsumexp(la[-1], axis=0))
        lls.append(ll)

        lb = np.zeros((T, n_states))
        for t in range(T - 2, -1, -1):
            lb[t] = _logsumexp(log_A + log_B[:, obs_arr[t + 1]][None, :] + lb[t + 1][None, :], axis=1)

        gamma = np.exp(la + lb - ll)
        xi_sum = np.zeros((n_states, n_states))
        for t in range(T - 1):
            log_xi = la[t][:, None] + log_A + log_B[:, obs_arr[t + 1]][None, :] + lb[t + 1][None, :] - ll
            xi_sum += np.exp(log_xi)

        pi = np.maximum(gamma[0], 1e-12)
        pi /= np.sum(pi)
        A = np.maximum(xi_sum, 1e-12)
        A /= np.sum(A, axis=1, keepdims=True)
        B_new = np.full((n_states, n_symbols), 1e-12)
        for t, o in enumerate(obs_arr):
            B_new[:, o] += gamma[t]
        B = B_new / np.sum(B_new, axis=1, keepdims=True)

    _, final_ll = forward_backward(obs_arr.tolist(), pi, A, B)
    lls.append(final_ll)
    return {"pi": pi, "A": A, "B": B, "log_likelihoods": lls}
