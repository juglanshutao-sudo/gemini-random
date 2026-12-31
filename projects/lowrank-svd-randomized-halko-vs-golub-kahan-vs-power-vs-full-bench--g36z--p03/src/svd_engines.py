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

def svd_randomized(A: np.ndarray, k: int, q: int = 0, p: int = 8, rng=None):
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

def svd_golub_kahan(A: np.ndarray, k: int, rng=None, steps: int = None):
    """Golub-Kahan Lanczos bidiagonalization with full reorthogonalization."""
    if rng is None:
        rng = np.random.default_rng(0)
    m, n = A.shape
    l = min(steps if steps is not None else k + 12, min(m, n))
    U = np.zeros((m, l))
    V = np.zeros((n, l))
    alpha = np.zeros(l)
    beta = np.zeros(max(l - 1, 0))
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    V[:, 0] = v
    for j in range(l):
        u = A @ V[:, j]
        if j > 0:
            u -= beta[j - 1] * U[:, j - 1]
            u -= U[:, :j] @ (U[:, :j].T @ u)
        a = np.linalg.norm(u)
        alpha[j] = a
        if a > 1e-14:
            U[:, j] = u / a
        if j + 1 < l:
            v = A.T @ U[:, j] - a * V[:, j]
            v -= V[:, :j + 1] @ (V[:, :j + 1].T @ v)
            b = np.linalg.norm(v)
            beta[j] = b
            if b > 1e-14:
                V[:, j + 1] = v / b
    B = np.diag(alpha)
    if l > 1:
        B += np.diag(beta, k=1)
    Ub, s, Vtb = np.linalg.svd(B, full_matrices=False)
    return U @ Ub[:, :k], s[:k], Vtb[:k, :] @ V.T

def svd_full_trunc(A: np.ndarray, k: int, rng=None):
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    return U[:, :k], s[:k], Vt[:k, :]

ENGINES = {
    "Halko rSVD (q=0)": svd_halko_q0,
    "Halko Power (q=2)": svd_halko_q2,
    "Golub-Kahan Lanczos": svd_golub_kahan,
    "Full np.linalg.svd": svd_full_trunc,
}
