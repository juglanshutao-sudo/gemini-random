"""Eigenvalue Solvers: Power Iteration, Wilkinson-Shifted QR, Lanczos, Arnoldi."""
from __future__ import annotations

import math
from typing import Dict, Tuple
import numpy as np


def _validate_square(A: np.ndarray, require_sym: bool = True) -> np.ndarray:
    A = np.asarray(A, dtype=np.float64)
    if A.ndim != 2 or A.shape[0] != A.shape[1] or A.shape[0] == 0:
        raise ValueError("A must be a non-empty square 2D matrix")
    if not np.all(np.isfinite(A)):
        raise ValueError("A must contain only finite entries")
    if require_sym:
        scale = max(float(np.max(np.abs(A))), 1.0)
        if not np.allclose(A, A.T, atol=1e-8 * scale, rtol=1e-6):
            raise ValueError("A must be symmetric for symmetric eigensolvers")
    return A


def power_iteration_topk(
    A: np.ndarray, k: int = 5, max_iter: int = 500, tol: float = 1e-10, seed: int = 0
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Top-k largest-magnitude eigenpairs via sign-aligned Power Iteration + twice-CGS deflation."""
    A = _validate_square(A, require_sym=True)
    n = A.shape[0]
    if k < 1:
        raise ValueError("k must be >= 1")
    k_eff = min(k, n)
    rng = np.random.default_rng(seed)
    B = A.copy()
    vals = np.zeros(k_eff, dtype=np.float64)
    vecs = np.zeros((n, k_eff), dtype=np.float64)
    total_mv = 0

    for j in range(k_eff):
        v = rng.standard_normal(n)
        v /= max(float(np.linalg.norm(v)), 1e-30)
        lam = 0.0
        for _ in range(max_iter):
            w = B @ v
            total_mv += 1
            # Twice-is-enough CGS orthogonalization against previously deflated vectors
            if j > 0:
                Q_prev = vecs[:, :j]
                w = w - Q_prev @ (Q_prev.T @ w)
                w = w - Q_prev @ (Q_prev.T @ w)
            lam = float(np.dot(v, w))
            nrm = float(np.linalg.norm(w))
            if nrm < 1e-30:
                break
            v_new = w / nrm
            # Sign-aligned convergence check (handles negative eigenvalues!)
            if min(float(np.linalg.norm(v_new - v)), float(np.linalg.norm(v_new + v))) < tol:
                v = v_new
                break
            v = v_new
        Av = A @ v
        total_mv += 1
        lam = float(np.dot(v, Av))
        vals[j] = lam
        vecs[:, j] = v
        B = B - lam * np.outer(v, v)

    order = np.argsort(-vals)
    return vals[order], vecs[:, order], {"matvecs": float(total_mv)}


def householder_tridiagonal(A: np.ndarray) -> np.ndarray:
    """Reduce symmetric A to symmetric tridiagonal form T with scale-aware skip."""
    A = _validate_square(A, require_sym=True)
    n = A.shape[0]
    T = A.copy()
    tiny = np.finfo(np.float64).tiny
    for k in range(n - 2):
        x = T[k + 1 :, k]
        norm_x = float(np.linalg.norm(x))
        if norm_x <= tiny:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        u = x.copy()
        u[0] += sign * norm_x
        u_norm = float(np.linalg.norm(u))
        if u_norm <= tiny:
            continue
        u /= u_norm
        p = 2.0 * (T[k + 1 :, k + 1 :] @ u)
        K = float(np.dot(u, p))
        q = p - K * u
        T[k + 1 :, k + 1 :] -= np.outer(u, q) + np.outer(q, u)
        T[k + 1, k] = -sign * norm_x
        T[k, k + 1] = -sign * norm_x
        T[k + 2 :, k] = 0.0
        T[k, k + 2 :] = 0.0
    return 0.5 * (T + T.T)


def _wilkinson_shift(a: float, b: float, c: float) -> float:
    """Overflow-safe Wilkinson shift using math.hypot."""
    delta = 0.5 * (a - c)
    sign = 1.0 if delta >= 0.0 else -1.0
    denom = abs(delta) + math.hypot(delta, b)
    if denom == 0.0:
        return c
    return c - sign * (b * b) / denom


def _givens_tridiag_qr_step(d: np.ndarray, e: np.ndarray, lo: int, hi: int, mu: float) -> None:
    """Implicit O(m) Givens bulge-chasing Wilkinson-shifted QR step on T[lo:hi+1, lo:hi+1]."""
    x = d[lo] - mu
    z = e[lo]
    for k in range(lo, hi):
        r = math.hypot(x, z)
        if r == 0.0:
            c, s = 1.0, 0.0
        else:
            c, s = x / r, -z / r
        if k > lo:
            e[k - 1] = r
        dk, dk1, ek = d[k], d[k + 1], e[k]
        # Similarity transform G^T T G on 2x2 block (k, k+1)
        t1 = c * dk - s * ek
        t2 = c * ek - s * dk1
        t3 = s * dk + c * ek
        t4 = s * ek + c * dk1
        d[k] = c * t1 - s * t2
        e[k] = s * t1 + c * t2
        d[k + 1] = s * t3 + c * t4
        if k + 1 < hi:
            ek1 = e[k + 1]
            # Bulge introduced at (k+2, k)
            z = -s * ek1
            e[k + 1] = c * ek1
            x = e[k]


def qr_wilkinson_eigenvalues(
    A: np.ndarray, max_iter_per_eig: int = 120, tol: float = 1e-12
) -> Tuple[np.ndarray, Dict[str, float]]:
    """Full symmetric spectrum via Householder tridiagonalization + O(n^2) implicit Givens Wilkinson QR."""
    A = _validate_square(A, require_sym=True)
    n = A.shape[0]
    if n == 1:
        return np.array([float(A[0, 0])]), {"qr_sweeps": 0.0, "converged": 1.0}
    T = householder_tridiagonal(A)
    d = np.diag(T).copy()
    e = np.diag(T, k=1).copy()
    sweeps = 0
    converged = True

    hi = n - 1
    while hi > 0:
        it = 0
        while hi > 0:
            # Interior deflation scan
            lo = hi
            while lo > 0:
                scale = abs(d[lo - 1]) + abs(d[lo])
                if abs(e[lo - 1]) <= tol * (scale if scale > 0.0 else 1.0):
                    e[lo - 1] = 0.0
                    break
                lo -= 1
            if lo == hi:
                hi -= 1
                break
            if it >= max_iter_per_eig:
                converged = False
                hi -= 1
                break
            mu = _wilkinson_shift(float(d[hi - 1]), float(e[hi - 1]), float(d[hi]))
            _givens_tridiag_qr_step(d, e, lo, hi, mu)
            sweeps += 1
            it += 1

    vals = np.sort(d)[::-1]
    return vals, {"qr_sweeps": float(sweeps), "converged": 1.0 if converged else 0.0}


def lanczos_topk(
    A: np.ndarray,
    k: int = 5,
    m_steps: int = 40,
    reorth: bool = True,
    seed: int = 0,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Lanczos tridiagonalization with matrix-norm scaled breakdown + orthogonalized restart."""
    A = _validate_square(A, require_sym=True)
    n = A.shape[0]
    if k < 1:
        raise ValueError("k must be >= 1")
    m = min(max(m_steps, k), n)
    rng = np.random.default_rng(seed)
    scale = max(float(np.linalg.norm(A, ord="fro")), 1e-30)

    Q = np.zeros((n, m), dtype=np.float64)
    alphas = np.zeros(m, dtype=np.float64)
    betas = np.zeros(max(m - 1, 0), dtype=np.float64)

    q = rng.standard_normal(n)
    q /= max(float(np.linalg.norm(q)), 1e-30)
    Q[:, 0] = q
    actual_m = 0
    restarts = 0

    for j in range(m):
        w = A @ Q[:, j]
        if j > 0 and betas[j - 1] != 0.0:
            w = w - betas[j - 1] * Q[:, j - 1]
        a = float(np.dot(Q[:, j], w))
        alphas[j] = a
        w = w - a * Q[:, j]
        if reorth:
            Q_prev = Q[:, : j + 1]
            w = w - Q_prev @ (Q_prev.T @ w)
            w = w - Q_prev @ (Q_prev.T @ w)
        actual_m = j + 1
        if j + 1 < m:
            b = float(np.linalg.norm(w))
            if b <= 1e-13 * scale:
                # Invariant subspace breakdown: orthogonalized random restart
                betas[j] = 0.0
                r = rng.standard_normal(n)
                Q_prev = Q[:, : j + 1]
                r = r - Q_prev @ (Q_prev.T @ r)
                r = r - Q_prev @ (Q_prev.T @ r)
                rn = float(np.linalg.norm(r))
                if rn <= 1e-13:
                    break
                Q[:, j + 1] = r / rn
                restarts += 1
            else:
                betas[j] = b
                Q[:, j + 1] = w / b

    T_m = np.diag(alphas[:actual_m])
    if actual_m > 1:
        T_m += np.diag(betas[: actual_m - 1], k=1) + np.diag(betas[: actual_m - 1], k=-1)
    ritz_vals, ritz_vecs = np.linalg.eigh(T_m)
    order = np.argsort(-ritz_vals)
    ritz_vals = ritz_vals[order]
    ritz_vecs = ritz_vecs[:, order]
    k_eff = min(k, actual_m)
    Q_used = Q[:, :actual_m]
    orth_loss = float(np.linalg.norm(Q_used.T @ Q_used - np.eye(actual_m), ord="fro"))
    approx_vecs = Q_used @ ritz_vecs[:, :k_eff]
    return ritz_vals[:k_eff], approx_vecs, {
        "steps_used": float(actual_m),
        "orth_loss": orth_loss,
        "restarts": float(restarts),
    }


def arnoldi_topk(
    A: np.ndarray, k: int = 5, m_steps: int = 40, seed: int = 0
) -> Tuple[np.ndarray, Dict[str, float]]:
    """Arnoldi iteration (modified Gram-Schmidt with reorthogonalization) for general/non-symmetric A."""
    A = _validate_square(A, require_sym=False)
    n = A.shape[0]
    if k < 1:
        raise ValueError("k must be >= 1")
    m = min(max(m_steps, k), n)
    rng = np.random.default_rng(seed)
    scale = max(float(np.linalg.norm(A, ord="fro")), 1e-30)

    Q = np.zeros((n, m + 1), dtype=np.float64)
    H = np.zeros((m + 1, m), dtype=np.float64)
    q0 = rng.standard_normal(n)
    Q[:, 0] = q0 / max(float(np.linalg.norm(q0)), 1e-30)
    actual_m = 0

    for j in range(m):
        w = A @ Q[:, j]
        # Twice-is-enough MGS
        for _ in range(2):
            for i in range(j + 1):
                h_ij = float(np.dot(Q[:, i], w))
                H[i, j] += h_ij
                w = w - h_ij * Q[:, i]
        h_next = float(np.linalg.norm(w))
        H[j + 1, j] = h_next
        actual_m = j + 1
        if h_next <= 1e-13 * scale:
            break
        Q[:, j + 1] = w / h_next

    ritz = np.linalg.eigvals(H[:actual_m, :actual_m])
    # Sort by descending real part (consistent with symmetric ordering when real)
    order = np.argsort(-np.real(ritz))
    k_eff = min(k, actual_m)
    Q_used = Q[:, :actual_m]
    orth_loss = float(np.linalg.norm(Q_used.T @ Q_used - np.eye(actual_m), ord="fro"))
    return ritz[order][:k_eff], {"steps_used": float(actual_m), "orth_loss": orth_loss}


def make_symmetric_regime(n: int, regime: str, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    G = rng.standard_normal((n, n))
    Q, _ = np.linalg.qr(G)
    if regime == "well_separated":
        eigs = np.concatenate([np.array([35.0, 28.0, 22.0, 17.0, 13.0]), np.linspace(8.0, 1.0, n - 5)])
    elif regime == "clustered_top":
        eigs = np.concatenate([np.array([10.0, 9.95, 9.90, 9.86, 9.82]), np.linspace(9.70, 1.0, n - 5)])
    elif regime == "geometric_stiff":
        eigs = np.geomspace(1e3, 1e-3, n)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    A = Q @ np.diag(eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, np.sort(eigs)[::-1]


def make_nonsymmetric_regime(n: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    """Non-normal shifted matrix with real dominant eigenvalues + complex conjugate pairs."""
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    B = np.zeros((n, n), dtype=np.float64)
    diag_vals = np.concatenate([np.array([25.0, 19.0, 14.0, 10.0, 7.0]), np.linspace(5.0, 0.5, n - 5)])
    np.fill_diagonal(B, diag_vals)
    # Add skew-symmetric / upper-triangular coupling for non-normality
    for i in range(5, n - 1, 2):
        B[i, i + 1] = 1.5
        B[i + 1, i] = -1.5
    A = Q @ B @ Q.T
    true_eigs = np.linalg.eigvals(A)
    order = np.argsort(-np.real(true_eigs))
    return A, true_eigs[order]
