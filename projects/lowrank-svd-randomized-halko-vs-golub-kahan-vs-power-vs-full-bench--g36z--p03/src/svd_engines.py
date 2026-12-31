import numpy as np

def make_spectral_matrix(m: int, n: int, spectrum: str, rng: np.random.Generator) -> np.ndarray:
    r = min(m, n)
    U, _ = np.linalg.qr(rng.standard_normal((m, r)))
    V, _ = np.linalg.qr(rng.standard_normal((n, r)))
    idx = np.arange(r, dtype=np.float64)
    if spectrum == "exponential":
        s = np.exp(-0.35 * idx)
    elif spectrum == "algebraic":
        s = (idx + 1.0) ** (-1.0)
    else:
        raise ValueError(f"Unknown spectrum: {spectrum}")
    return (U * s) @ V.T

def _validate_k(A: np.ndarray, k: int):
    if A.ndim != 2 or A.shape[0] == 0 or A.shape[1] == 0:
        raise ValueError("A must be a non-empty 2D matrix")
    if not isinstance(k, int) or isinstance(k, bool) or k < 1 or k > min(A.shape):
        raise ValueError(f"Rank k={k} must satisfy 1 <= k <= min(m, n)={min(A.shape)}")

def svd_randomized(A: np.ndarray, k: int, q: int = 0, p: int = 8, rng=None):
    _validate_k(A, k)
    if rng is None:
        rng = np.random.default_rng(0)
    m, n = A.shape
    l = min(k + p, min(m, n))
    Omega = rng.standard_normal((n, l))
    Y = A @ Omega
    Q, _ = np.linalg.qr(Y, mode="reduced")
    for _ in range(q):
        Z, _ = np.linalg.qr(A.T @ Q, mode="reduced")
        Q, _ = np.linalg.qr(A @ Z, mode="reduced")
    B = Q.T @ A
    Ub, s, Vt = np.linalg.svd(B, full_matrices=False)
    U = Q @ Ub[:, :k]
    return U, s[:k], Vt[:k, :]

def svd_halko_q0(A: np.ndarray, k: int, rng=None):
    return svd_randomized(A, k, q=0, p=8, rng=rng)

def svd_halko_q2(A: np.ndarray, k: int, rng=None):
    return svd_randomized(A, k, q=2, p=8, rng=rng)

def _ortho_restart(cols: np.ndarray, count: int, dim: int, rng: np.random.Generator) -> np.ndarray:
    for _ in range(8):
        v = rng.standard_normal(dim)
        if count > 0:
            v -= cols[:, :count] @ (cols[:, :count].T @ v)
            v -= cols[:, :count] @ (cols[:, :count].T @ v)
        nrm = float(np.linalg.norm(v))
        if nrm > 1e-12:
            return v / nrm
    return np.zeros(dim)

def svd_golub_kahan(A: np.ndarray, k: int, rng=None, p: int = 8):
    """Golub-Kahan Lanczos bidiagonalization (matched l=k+p, CGS2 reorthogonalization, breakdown restart)."""
    _validate_k(A, k)
    if rng is None:
        rng = np.random.default_rng(0)
    m, n = A.shape
    l = min(k + p, min(m, n))
    U = np.zeros((m, l))
    V = np.zeros((n, l))
    alpha = np.zeros(l)
    beta = np.zeros(max(l - 1, 0))
    V[:, 0] = _ortho_restart(V, 0, n, rng)
    for j in range(l):
        u = A @ V[:, j]
        if j > 0:
            u -= beta[j - 1] * U[:, j - 1]
            # Two-pass CGS2 reorthogonalization
            u -= U[:, :j] @ (U[:, :j].T @ u)
            u -= U[:, :j] @ (U[:, :j].T @ u)
        a = float(np.linalg.norm(u))
        if a > 1e-13:
            alpha[j] = a
            U[:, j] = u / a
        else:
            alpha[j] = 0.0
            U[:, j] = _ortho_restart(U, j, m, rng)
        if j + 1 < l:
            v = A.T @ U[:, j] - alpha[j] * V[:, j]
            v -= V[:, :j + 1] @ (V[:, :j + 1].T @ v)
            v -= V[:, :j + 1] @ (V[:, :j + 1].T @ v)
            b = float(np.linalg.norm(v))
            if b > 1e-13:
                beta[j] = b
                V[:, j + 1] = v / b
            else:
                beta[j] = 0.0
                V[:, j + 1] = _ortho_restart(V, j + 1, n, rng)
    B = np.diag(alpha)
    if l > 1:
        B += np.diag(beta, k=1)
    Ub, s, Vtb = np.linalg.svd(B, full_matrices=False)
    return U @ Ub[:, :k], s[:k], Vtb[:k, :] @ V.T

def svd_full_trunc(A: np.ndarray, k: int, rng=None):
    _validate_k(A, k)
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    return U[:, :k], s[:k], Vt[:k, :]

ENGINES = {
    "Halko rSVD (q=0)": svd_halko_q0,
    "Halko Power (q=2)": svd_halko_q2,
    "Golub-Kahan Lanczos": svd_golub_kahan,
    "Full np.linalg.svd": svd_full_trunc,
}
