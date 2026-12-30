"""Optimal Transport solvers: Exact EMD (LP & Assignment), Log-Domain Sinkhorn, and Sliced Wasserstein."""
import numpy as np
from scipy.optimize import linprog, linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.spatial.distance import cdist
from scipy.special import logsumexp


def pairwise_sq_euclidean(X, Y):
    """Squared Euclidean cost matrix C_ij = ||x_i - y_j||_2^2."""
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    if X.ndim != 2 or Y.ndim != 2 or X.shape[1] != Y.shape[1]:
        raise ValueError("X and Y must be 2D arrays with matching feature dimension")
    return cdist(X, Y, metric="sqeuclidean")


def exact_emd_lp(C, a=None, b=None, use_assignment_fastpath=True):
    """Exact discrete optimal transport.

    For uniform n x n marginals (a_i = b_j = 1/n), Birkhoff-von Neumann theorem guarantees
    an exact permutation optimum solvable via Jonker-Volgenant linear_sum_assignment.
    For general non-uniform marginals, solves the exact HiGHS LP with vectorized CSR constraints.
    Returns (transport_cost, plan_matrix, marginal_err).
    """
    C = np.asarray(C, dtype=np.float64)
    n, m = C.shape
    a = np.full(n, 1.0 / n) if a is None else np.asarray(a, dtype=np.float64)
    b = np.full(m, 1.0 / m) if b is None else np.asarray(b, dtype=np.float64)
    if not (np.isclose(a.sum(), 1.0) and np.isclose(b.sum(), 1.0)):
        raise ValueError("Marginals a and b must sum to 1")
    if np.any(a < 0) or np.any(b < 0):
        raise ValueError("Marginals must be non-negative")

    if use_assignment_fastpath and n == m and np.allclose(a, 1.0 / n) and np.allclose(b, 1.0 / m):
        row_ind, col_ind = linear_sum_assignment(C)
        P = np.zeros((n, m), dtype=np.float64)
        P[row_ind, col_ind] = 1.0 / n
        cost = float(C[row_ind, col_ind].sum() / n)
        return cost, P, 0.0

    # Vectorized sparse equality constraints: row sums = a, col sums = b (drop last redundant col)
    idx = np.arange(n * m)
    rows_r = idx // m
    cols_c = idx % m
    mask_c = cols_c < (m - 1)
    r_idx = np.concatenate([rows_r, n + cols_c[mask_c]])
    c_idx = np.concatenate([idx, idx[mask_c]])
    data = np.ones(len(r_idx), dtype=np.float64)
    A_eq = coo_matrix((data, (r_idx, c_idx)), shape=(n + m - 1, n * m)).tocsr()
    b_eq = np.concatenate([a, b[:-1]])

    res = linprog(C.ravel(), A_eq=A_eq, b_eq=b_eq, bounds=(0.0, None), method="highs")
    if not res.success:
        raise RuntimeError(f"EMD LP failed: {res.message}")
    P = res.x.reshape(n, m)
    marg_err = float(max(np.max(np.abs(P.sum(axis=1) - a)), np.max(np.abs(P.sum(axis=0) - b))))
    return float(np.sum(P * C)), P, marg_err


def sinkhorn_log(C, eps=0.05, a=None, b=None, max_iter=1000, tol=1e-7):
    """Log-domain stabilized Sinkhorn-Knopp optimal transport."""
    if eps <= 0:
        raise ValueError("eps must be positive")
    C = np.asarray(C, dtype=np.float64)
    n, m = C.shape
    a = np.full(n, 1.0 / n) if a is None else np.asarray(a, dtype=np.float64)
    b = np.full(m, 1.0 / m) if b is None else np.asarray(b, dtype=np.float64)
    log_a = np.log(np.clip(a, 1e-300, None))
    log_b = np.log(np.clip(b, 1e-300, None))

    f = np.zeros(n, dtype=np.float64)
    g = np.zeros(m, dtype=np.float64)
    K_log = -C / eps

    n_iter = 0
    for it in range(1, max_iter + 1):
        n_iter = it
        f = eps * (log_a - logsumexp(K_log + g[None, :] / eps, axis=1))
        g = eps * (log_b - logsumexp(K_log + f[:, None] / eps, axis=0))
        if it % 10 == 0 or it == max_iter:
            log_P = (f[:, None] + g[None, :] - C) / eps
            P = np.exp(log_P)
            err = float(max(np.max(np.abs(P.sum(axis=1) - a)), np.max(np.abs(P.sum(axis=0) - b))))
            if err < tol:
                return float(np.sum(P * C)), P, err, n_iter

    log_P = (f[:, None] + g[None, :] - C) / eps
    P = np.exp(log_P)
    err = float(max(np.max(np.abs(P.sum(axis=1) - a)), np.max(np.abs(P.sum(axis=0) - b))))
    return float(np.sum(P * C)), P, err, n_iter


def sliced_wasserstein_sq(X, Y, n_projections=128, seed=0):
    """Monte-Carlo squared Sliced Wasserstein-2 distance (exact 1D sort per projection)."""
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    if X.shape != Y.shape or X.ndim != 2:
        raise ValueError("X and Y must have the same 2D shape (n, d)")
    if n_projections <= 0:
        raise ValueError("n_projections must be positive")
    rng = np.random.default_rng(seed)
    d = X.shape[1]
    dirs = rng.normal(size=(d, n_projections))
    dirs /= np.linalg.norm(dirs, axis=0, keepdims=True)
    proj_x = np.sort(X @ dirs, axis=0)
    proj_y = np.sort(Y @ dirs, axis=0)
    raw_sw2 = float(np.mean((proj_x - proj_y) ** 2))
    return raw_sw2, raw_sw2 * d


def make_clouds(regime, n, d, seed=0):
    rng = np.random.default_rng(seed)
    if regime == "gaussian_shift":
        X = rng.normal(0.0, 1.0, size=(n, d))
        shift = np.zeros(d)
        shift[0] = 1.5
        shift[1 % d] = -0.8
        Y = rng.normal(0.0, 1.0, size=(n, d)) + shift
    elif regime == "multimodal_mix":
        half = n // 2
        X = np.vstack([
            rng.normal(-1.5, 0.45, size=(half, d)),
            rng.normal(1.5, 0.45, size=(n - half, d)),
        ])
        Y = np.vstack([
            rng.normal(-0.5, 0.6, size=(half, d)),
            rng.normal(2.2, 0.35, size=(n - half, d)),
        ])
    elif regime == "heavy_tailed":
        X = rng.standard_t(df=3.0, size=(n, d)) * 0.6
        Y = rng.standard_t(df=3.0, size=(n, d)) * 0.6 + 0.8 / np.sqrt(d)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    return X, Y
