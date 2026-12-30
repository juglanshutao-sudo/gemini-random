import math
import numpy as np

def _check_square(A):
    M = np.asarray(A, dtype=float)
    if M.ndim != 2 or M.shape[0] != M.shape[1] or M.shape[0] == 0:
        raise ValueError("Matrix must be non-empty square 2D")
    if not np.all(np.isfinite(M)):
        raise ValueError("Matrix must contain finite entries")
    return M

def expm_taylor(A, order=24):
    M = _check_square(A)
    n = M.shape[0]
    res = np.eye(n, dtype=float)
    term = np.eye(n, dtype=float)
    for k in range(1, order + 1):
        term = (term @ M) / k
        res = res + term
        if np.linalg.norm(term, ord=1) < 1e-16 * np.linalg.norm(res, ord=1):
            break
    return res

def expm_pade_scaling(A):
    # Higham scaling-and-squaring with diagonal [6/6] Pade approximant
    M = _check_square(A)
    n = M.shape[0]
    norm1 = float(np.linalg.norm(M, ord=1))
    s = max(0, int(math.ceil(math.log2(max(norm1 / 0.5, 1.0)))))
    B = M / (2.0 ** s)
    b = [1.0, 0.5, 5.0 / 44.0, 1.0 / 66.0, 1.0 / 792.0, 1.0 / 15840.0, 1.0 / 665280.0]
    I = np.eye(n, dtype=float)
    B2 = B @ B
    B4 = B2 @ B2
    B6 = B4 @ B2
    U = B @ (b[1] * I + b[3] * B2 + b[5] * B4)
    V = b[0] * I + b[2] * B2 + b[4] * B4 + b[6] * B6
    R = np.linalg.solve(V - U, V + U)
    for _ in range(s):
        R = R @ R
    return R

def expm_eig(A):
    M = _check_square(A)
    vals, vecs = np.linalg.eig(M)
    try:
        inv_vecs = np.linalg.inv(vecs)
    except np.linalg.LinAlgError:
        inv_vecs = np.linalg.pinv(vecs)
    res = (vecs * np.exp(vals)) @ inv_vecs
    return np.real(res)

def expm_arnoldi_action(A, v, m=16):
    # Compute exp(A) v via m-step Arnoldi projection onto Krylov subspace
    M = _check_square(A)
    v = np.asarray(v, dtype=float).ravel()
    n = M.shape[0]
    m = min(m, n)
    beta = float(np.linalg.norm(v))
    if beta == 0.0:
        return np.zeros(n)
    V = np.zeros((n, m + 1), dtype=float)
    H = np.zeros((m + 1, m), dtype=float)
    V[:, 0] = v / beta
    k_eff = m
    for j in range(m):
        w = M @ V[:, j]
        for i in range(j + 1):
            H[i, j] = float(np.dot(V[:, i], w))
            w = w - H[i, j] * V[:, i]
        H[j + 1, j] = float(np.linalg.norm(w))
        if H[j + 1, j] < 1e-13:
            k_eff = j + 1
            break
        V[:, j + 1] = w / H[j + 1, j]
    Hm = H[:k_eff, :k_eff]
    eHm = expm_pade_scaling(Hm)
    return beta * (V[:, :k_eff] @ eHm[:, 0])
