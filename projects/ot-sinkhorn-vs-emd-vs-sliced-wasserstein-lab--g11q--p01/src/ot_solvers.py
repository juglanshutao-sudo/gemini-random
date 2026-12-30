"""Optimal Transport solvers (V2): Exact EMD (Assignment & HiGHS LP), Log-Sinkhorn, Sinkhorn Divergence, Sliced Wasserstein."""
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
    if not (np.all(np.isfinite(X)) and np.all(np.isfinite(Y))):
        raise ValueError("X and Y must contain only finite values")
    return cdist(X, Y, metric="sqeuclidean")


def _validate_marginals(C, a, b):
    C = np.asarray(C, dtype=np.float64)
    if C.ndim != 2 or C.shape[0] == 0 or C.shape[1] == 0:
        raise ValueError("Cost matrix C must be a non-empty 2D array")
    if not np.all(np.isfinite(C)):
        raise ValueError("Cost matrix C must be finite")
    n, m = C.shape
    a = np.full(n, 1.0 / n) if a is None else np.asarray(a, dtype=np.float64)
    b = np.full(m, 1.0 / m) if b is None else np.asarray(b, dtype=np.float64)
    if a.ndim != 1 or b.ndim != 1 or a.shape[0] != n or b.shape[0] != m:
        raise ValueError("Marginals a and b must be 1D arrays matching C.shape")
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        raise ValueError("Marginals must be finite")
    if np.any(a < 0) or np.any(b < 0):
        raise ValueError("Marginals must be non-negative")
    if not (np.isclose(a.sum(), 1.0, atol=1e-7) and np.isclose(b.sum(), 1.0, atol=1e-7)):
        raise ValueError("Marginals a and b must sum to 1")
    return C, a, b


def exact_emd_lp(C, a=None, b=None, use_assignment_fastpath=True):
    """Exact discrete optimal transport.

    When use_assignment_fastpath=True and marginals are uniform on an n x n matrix,
    uses exact Jonker-Volgenant linear_sum_assignment (Birkhoff-von Neumann theorem).
    Otherwise solves the exact HiGHS LP with vectorized sparse CSR constraints.
    Returns (transport_cost, plan_matrix, marginal_err).
    """
    C, a, b = _validate_marginals(C, a, b)
    n, m = C.shape

    if use_assignment_fastpath and n == m and np.allclose(a, 1.0 / n) and np.allclose(b, 1.0 / m):
        row_ind, col_ind = linear_sum_assignment(C)
        P = np.zeros((n, m), dtype=np.float64)
        P[row_ind, col_ind] = 1.0 / n
        cost = float(C[row_ind, col_ind].sum() / n)
        return cost, P, 0.0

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


def sinkhorn_log(C, eps=0.05, a=None, b=None, max_iter=2000, tol=1e-7):
    """Log-domain stabilized Sinkhorn-Knopp optimal transport.

    Returns (transport_cost, plan_matrix, marginal_err, n_iter, converged).
    """
    if not (np.isfinite(eps) and eps > 0):
        raise ValueError("eps must be finite and positive")
    C, a, b = _validate_marginals(C, a, b)
    n, m = C.shape

    # Restrict strictly to positive-mass support
    pos_a = a > 0
    pos_b = b > 0
    C_sub = C[np.ix_(pos_a, pos_b)]
    a_sub = a[pos_a]
    b_sub = b[pos_b]
    log_a = np.log(a_sub)
    log_b = np.log(b_sub)

    f = np.zeros(len(a_sub), dtype=np.float64)
    g = np.zeros(len(b_sub), dtype=np.float64)
    K_log = -C_sub / eps

    converged = False
    n_iter = 0
    err = float("inf")
    for it in range(1, max_iter + 1):
        n_iter = it
        f = eps * (log_a - logsumexp(K_log + g[None, :] / eps, axis=1))
        g = eps * (log_b - logsumexp(K_log + f[:, None] / eps, axis=0))
        if it % 5 == 0 or it == max_iter:
            P_sub = np.exp((f[:, None] + g[None, :] - C_sub) / eps)
            err = float(max(np.max(np.abs(P_sub.sum(axis=1) - a_sub)), np.max(np.abs(P_sub.sum(axis=0) - b_sub))))
            if err < tol:
                converged = True
                break

    P_sub = np.exp((f[:, None] + g[None, :] - C_sub) / eps)
    P = np.zeros((n, m), dtype=np.float64)
    P[np.ix_(pos_a, pos_b)] = P_sub
    cost = float(np.sum(P_sub * C_sub))
    return cost, P, err, n_iter, converged


def sinkhorn_divergence_log(X, Y, eps=0.05, a=None, b=None, max_iter=2000, tol=1e-7):
    """Debiased Sinkhorn divergence S_eps(X, Y) = OT_eps(X, Y) - 0.5*OT_eps(X, X) - 0.5*OT_eps(Y, Y)."""
    C_xy = pairwise_sq_euclidean(X, Y)
    C_xx = pairwise_sq_euclidean(X, X)
    C_yy = pairwise_sq_euclidean(Y, Y)
    ot_xy, _, err_xy, it_xy, conv_xy = sinkhorn_log(C_xy, eps=eps, a=a, b=b, max_iter=max_iter, tol=tol)
    ot_xx, _, err_xx, it_xx, conv_xx = sinkhorn_log(C_xx, eps=eps, a=a, b=a, max_iter=max_iter, tol=tol)
    ot_yy, _, err_yy, it_yy, conv_yy = sinkhorn_log(C_yy, eps=eps, a=b, b=b, max_iter=max_iter, tol=tol)
    div = max(0.0, ot_xy - 0.5 * ot_xx - 0.5 * ot_yy)
    return float(div), max(err_xy, err_xx, err_yy), int(it_xy + it_xx + it_yy), bool(conv_xy and conv_xx and conv_yy)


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
    norms = np.maximum(np.linalg.norm(dirs, axis=0, keepdims=True), 1e-12)
    dirs /= norms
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
