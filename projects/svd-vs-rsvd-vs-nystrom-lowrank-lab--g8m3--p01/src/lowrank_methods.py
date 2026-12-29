"""Low-rank matrix approximation methods: Exact SVD, Randomized SVD (HMT), and Nystrom."""
from __future__ import annotations

import numpy as np
from scipy.linalg import svd as scipy_svd


def _validate_matrix_and_rank(A: np.ndarray, k: int) -> None:
    if A.ndim != 2 or A.size == 0:
        raise ValueError("A must be a non-empty 2D matrix")
    if not np.all(np.isfinite(A)):
        raise ValueError("A contains NaN or Inf values")
    if k < 1 or k > min(A.shape):
        raise ValueError(f"Rank k={k} must be in [1, {min(A.shape)}]")


def exact_truncated_svd(A: np.ndarray, k: int) -> np.ndarray:
    """Exact rank-k truncated SVD via LAPACK divide-and-conquer."""
    _validate_matrix_and_rank(A, k)
    U, s, Vt = scipy_svd(A, full_matrices=False)
    return (U[:, :k] * s[:k]) @ Vt[:k, :]


def randomized_svd(
    A: np.ndarray,
    k: int,
    oversampling: int = 10,
    n_iter: int = 0,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Halko-Martinsson-Tropp (2011) Randomized SVD with QR-stabilized subspace iteration."""
    _validate_matrix_and_rank(A, k)
    if oversampling < 0:
        raise ValueError("oversampling must be >= 0")
    if n_iter < 0:
        raise ValueError("n_iter must be >= 0")
    m, n = A.shape
    if rng is None:
        rng = np.random.default_rng(0)
    ell = min(k + oversampling, min(m, n))
    Omega = rng.standard_normal((n, ell))
    Y = A @ Omega
    Q, _ = np.linalg.qr(Y, mode="reduced")
    for _ in range(n_iter):
        Z, _ = np.linalg.qr(A.T @ Q, mode="reduced")
        Q, _ = np.linalg.qr(A @ Z, mode="reduced")
    B = Q.T @ A
    Ub, s, Vt = scipy_svd(B, full_matrices=False)
    U = Q @ Ub[:, :k]
    return (U * s[:k]) @ Vt[:k, :]


def nystrom_approximation(
    A: np.ndarray,
    k: int,
    oversampling: int = 10,
    sampling: str = "uniform",
    ridge: float = 1e-12,
    lev_lambda: float = 1e-2,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Symmetric PSD Nystrom approximation using uniform, diag+colnorm heuristic, or exact ridge leverage scores."""
    _validate_matrix_and_rank(A, k)
    if oversampling < 0:
        raise ValueError("oversampling must be >= 0")
    m, n = A.shape
    if m != n or not np.allclose(A, A.T, atol=1e-8):
        raise ValueError("Nystrom requires a square symmetric PSD matrix")
    if rng is None:
        rng = np.random.default_rng(0)
    ell = min(k + oversampling, n)

    if sampling == "uniform":
        idx = rng.choice(n, size=ell, replace=False)
    elif sampling == "diag_colnorm":
        diag = np.maximum(np.diag(A), 0.0)
        col_sq = np.sum(A * A, axis=0)
        weights = diag + np.sqrt(np.maximum(col_sq, 0.0)) + 1e-12
        probs = weights / np.sum(weights)
        idx = rng.choice(n, size=ell, replace=False, p=probs)
    elif sampling == "ridge_leverage":
        # Exact ridge leverage scores: l_i(lambda) = [A (A + lambda I)^{-1}]_{ii}
        lam = max(0.5 * float(np.trace(A)) / max(k, 1), 1e-12)
        M = A + lam * np.eye(n)
        X = np.linalg.solve(M, A)
        lev = np.maximum(np.diag(X), 0.0) + 1e-12
        probs = lev / np.sum(lev)
        idx = rng.choice(n, size=ell, replace=False, p=probs)
    else:
        raise ValueError(f"Unknown sampling mode: {sampling}")

    C = A[:, idx]
    W = A[np.ix_(idx, idx)]
    W = 0.5 * (W + W.T)
    eigvals, eigvecs = np.linalg.eigh(W)
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]
    eigvecs = eigvecs[:, order]

    top_ev = float(eigvals[0])
    if top_ev <= 0.0:
        return np.zeros_like(A)
    tol = max(ridge * top_ev, np.finfo(float).eps * n * top_ev)
    keep = min(k, int(np.sum(eigvals > tol)))
    if keep == 0:
        return np.zeros_like(A)
    inv_sqrt = 1.0 / np.sqrt(eigvals[:keep])
    F = C @ (eigvecs[:, :keep] * inv_sqrt)
    return F @ F.T


def make_psd_matrix(regime: str, n: int = 400, seed: int = 0) -> np.ndarray:
    """Generate benchmark symmetric PSD matrices with controlled spectra and coherence."""
    rng = np.random.default_rng(seed)
    idx = np.arange(1, n + 1, dtype=np.float64)

    if regime == "fast_decay_psd":
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        eigs = idx ** (-2.5)
        A = (Q * eigs) @ Q.T
    elif regime == "slow_decay_psd":
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        eigs = idx ** (-0.7)
        A = (Q * eigs) @ Q.T
    elif regime == "coherent_spiked_psd":
        eigs_bg = 0.05 * (idx ** (-0.8))
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        A = (Q * eigs_bg) @ Q.T
        # 20 sparse-block coherent spikes (each supported on 2 rotated coords, not pure axis-aligned)
        spike_vals = 5.0 * (np.arange(1, 21, dtype=np.float64) ** (-0.4))
        for j, val in enumerate(spike_vals):
            v = np.zeros(n)
            v[2 * j] = 0.8
            v[2 * j + 1] = 0.6
            A += val * np.outer(v, v)
    else:
        raise ValueError(f"Unknown regime: {regime}")

    return 0.5 * (A + A.T)


def approximation_errors(A: np.ndarray, A_hat: np.ndarray) -> dict[str, float]:
    diff = A - A_hat
    frob_a = float(np.linalg.norm(A, ord="fro"))
    spec_a = float(np.linalg.norm(A, ord=2))
    return {
        "rel_fro": float(np.linalg.norm(diff, ord="fro")) / max(frob_a, 1e-15),
        "rel_spec": float(np.linalg.norm(diff, ord=2)) / max(spec_a, 1e-15),
    }
