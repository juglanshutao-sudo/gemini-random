import math
import numpy as np


def _check_square(A):
    M = np.asarray(A, dtype=float)
    if M.ndim != 2 or M.shape[0] != M.shape[1] or M.shape[0] == 0 or not np.all(np.isfinite(M)):
        raise ValueError("Matrix must be non-empty square 2D finite float array")
    return M


def expm_taylor(A, order=24):
    if not isinstance(order, int) or isinstance(order, bool) or order < 0:
        raise ValueError("order must be a non-negative integer")
    M = _check_square(A)
    n = M.shape[0]
    res = np.eye(n)
    term = np.eye(n)
    for k in range(1, order + 1):
        term = (term @ M) / k
        res = res + term
        if not np.all(np.isfinite(res)):
            break
        if np.linalg.norm(term, ord=1) < 1e-16:
            break
    return res


def expm_taylor_scaling(A, order=18):
    """Taylor series with Higham-style scaling and squaring."""
    M = _check_square(A)
    norm1 = float(np.linalg.norm(M, ord=1))
    s = max(0, int(math.ceil(math.log2(norm1 / 0.5)))) if norm1 > 0.5 else 0
    Ms = M / (2.0 ** s)
    R = expm_taylor(Ms, order=order)
    for _ in range(s):
        R = R @ R
    return R


def expm_pade_scaling(A):
    """Scaling and squaring with diagonal [6/6] Pade approximant."""
    M = _check_square(A)
    n = M.shape[0]
    norm1 = float(np.linalg.norm(M, ord=1))
    s = max(0, int(math.ceil(math.log2(norm1 / 0.5)))) if norm1 > 0.5 else 0
    Ms = M / (2.0 ** s)
    I = np.eye(n)
    M2 = Ms @ Ms
    M4 = M2 @ M2
    M6 = M4 @ M2
    b = [1.0, 0.5, 5.0 / 44.0, 1.0 / 66.0, 1.0 / 792.0, 1.0 / 15840.0, 1.0 / 665280.0]
    U = Ms @ (b[1] * I + b[3] * M2 + b[5] * M4)
    V = b[0] * I + b[2] * M2 + b[4] * M4 + b[6] * M6
    R = np.linalg.solve(V - U, V + U)
    for _ in range(s):
        R = R @ R
    return R


def expm_eig(A):
    """Eigendecomposition exp(A) = V diag(exp(lambda)) V^-1 (with overflow guard)."""
    M = _check_square(A)
    vals, vecs = np.linalg.eig(M)
    if np.any(np.real(vals) > 700.0):
        raise OverflowError("Eigenvalue real part exceeds float64 exp limit (>700)")
    exp_vals = np.exp(vals)
    R = vecs @ np.diag(exp_vals) @ np.linalg.inv(vecs)
    return np.real(R)


def expm_arnoldi_action(A, v, m=16):
    """Krylov subspace Arnoldi approximation with double-pass MGS reorthogonalization."""
    if not isinstance(m, int) or isinstance(m, bool) or m < 1:
        raise ValueError("Krylov subspace dimension m must be an integer >= 1")
    M = _check_square(A)
    v = np.asarray(v, dtype=float).ravel()
    n = M.shape[0]
    if v.size != n or not np.all(np.isfinite(v)):
        raise ValueError("Vector v must be finite and match matrix dimension n")
    beta = float(np.linalg.norm(v))
    if beta == 0.0:
        return np.zeros_like(v)
    k = min(m, n)
    V = np.zeros((n, k + 1), dtype=float)
    H = np.zeros((k + 1, k), dtype=float)
    V[:, 0] = v / beta
    k_eff = k
    for j in range(k):
        w = M @ V[:, j]
        # Double-pass Modified Gram-Schmidt for orthogonality on non-normal matrices
        for _pass in range(2):
            for i in range(j + 1):
                hij = float(np.dot(V[:, i], w))
                H[i, j] += hij
                w = w - hij * V[:, i]
        h_next = float(np.linalg.norm(w))
        H[j + 1, j] = h_next
        if h_next < 1e-13:
            k_eff = j + 1
            break
        V[:, j + 1] = w / h_next
    Hm = H[:k_eff, :k_eff]
    e1 = np.zeros(k_eff)
    e1[0] = 1.0
    ym = expm_pade_scaling(Hm) @ e1
    return beta * (V[:, :k_eff] @ ym)
