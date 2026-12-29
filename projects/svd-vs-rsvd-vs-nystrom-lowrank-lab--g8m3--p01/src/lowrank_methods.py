"""Low-rank matrix approximation methods: Exact SVD, Randomized SVD (HMT), and Nystrom."""
from __future__ import annotations

import numpy as np
from scipy.linalg import svd as scipy_svd


def exact_truncated_svd(A: np.ndarray, k: int) -> np.ndarray:
    """Exact rank-k truncated SVD via LAPACK divide-and-conquer."""
    if k < 1 or k > min(A.shape):
        raise ValueError(f"Rank k={k} must be in [1, {min(A.shape)}]")
    U, s, Vt = scipy_svd(A, full_matrices=False, check_finite=False)
    return (U[:, :k] * s[:k]) @ Vt[:k, :]


def randomized_svd(
    A: np.ndarray,
    k: int,
    oversampling: int = 10,
    n_iter: int = 0,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Halko-Martinsson-Tropp (2011) Randomized SVD with QR-stabilized subspace iteration."""
    m, n = A.shape
    if k < 1 or k > min(m, n):
        raise ValueError(f"Rank k={k} must be in [1, {min(m, n)}]")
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
    Ub, s, Vt = scipy_svd(B, full_matrices=False, check_finite=False)
    U = Q @ Ub[:, :k]
    return (U * s[:k]) @ Vt[:k, :]


def nystrom_approximation(
    A: np.ndarray,
    k: int,
    oversampling: int = 10,
    sampling: str = "uniform",
    ridge: float = 1e-12,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Symmetric PSD Nystrom approximation using uniform or diagonal/col-norm importance sampling."""
    m, n = A.shape
    if m != n:
        raise ValueError("Nystrom requires a square symmetric PSD matrix")
    if k < 1 or k > n:
        raise ValueError(f"Rank k={k} must be in [1, {n}]")
    if rng is None:
        rng = np.random.default_rng(0)
    ell = min(k + oversampling, n)

    if sampling == "uniform":
        idx = rng.choice(n, size=ell, replace=False)
    elif sampling == "diag_leverage":
        # For PSD A, A_ii = ||phi_i||^2; ridge-smoothed diagonal/col-norm importance sampling
        diag = np.maximum(np.diag(A), 0.0)
        col_sq = np.sum(A * A, axis=0)
        weights = diag + np.sqrt(np.maximum(col_sq, 0.0)) + 1e-12
        probs = weights / np.sum(weights)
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

    # Truncate to rank k with ridge threshold
    tol = max(ridge * max(float(eigvals[0]), 1.0), 1e-15)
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
        # High-coherence spikes concentrated on first 20 coordinates + slow background
        eigs_bg = 0.05 * (idx ** (-0.8))
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        A = (Q * eigs_bg) @ Q.T
        # Add 20 coherent coordinate-aligned rank-1 spikes
        spike_vals = 5.0 * (np.arange(1, 21, dtype=np.float64) ** (-0.4))
        for j, val in enumerate(spike_vals):
            v = np.zeros(n)
            v[j] = 1.0
            A += val * np.outer(v, v)
    else:
        raise ValueError(f"Unknown regime: {regime}")

    return 0.5 * (A + A.T)


def approximation_errors(A: np.ndarray, A_hat: np.ndarray) -> dict[str, float]:
    """Compute relative Frobenius and relative Spectral (2-norm) errors."""
    diff = A - A_hat
    frob_a = float(np.linalg.norm(A, ord="fro"))
    spec_a = float(np.linalg.norm(A, ord=2))
    return {
        "rel_fro": float(np.linalg.norm(diff, ord="fro")) / max(frob_a, 1e-15),
        "rel_spec": float(np.linalg.norm(diff, ord=2)) / max(spec_a, 1e-15),
    }
