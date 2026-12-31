import numpy as np
from scipy.optimize import nnls as scipy_nnls
from scipy.linalg import cho_factor, cho_solve


def _validate_nnls(A: np.ndarray, b: np.ndarray):
    A = np.asarray(A, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if A.ndim != 2 or b.ndim != 1 or A.shape[0] != b.shape[0]:
        raise ValueError("A must be (m, n) and b must be (m,)")
    if not (np.all(np.isfinite(A)) and np.all(np.isfinite(b))):
        raise ValueError("Inputs contain NaN or Inf")
    return A, b


def solve_nnls_lawson_hanson(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    A, b = _validate_nnls(A, b)
    if A.shape[1] == 0:
        return np.zeros(0, dtype=np.float64)
    x, _ = scipy_nnls(A, b)
    return x


def solve_nnls_fnnls(A: np.ndarray, b: np.ndarray, tol: float = 1e-10, max_iter: int = 1000) -> np.ndarray:
    '''Bro & De Jong (1997) Fast NNLS operating on precomputed normal equations A^T A, A^T b.'''
    A, b = _validate_nnls(A, b)
    n = A.shape[1]
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    AtA = A.T @ A
    Atb = A.T @ b
    P = np.zeros(n, dtype=bool)
    x = np.zeros(n, dtype=np.float64)
    w = Atb - AtA @ x
    it = 0
    while np.any(~P) and it < max_iter:
        w_masked = np.where(~P, w, -np.inf)
        t = int(np.argmax(w_masked))
        if w_masked[t] <= tol:
            break
        P[t] = True
        while it < max_iter:
            it += 1
            idx = np.flatnonzero(P)
            s = np.zeros(n, dtype=np.float64)
            s[idx] = np.linalg.lstsq(AtA[np.ix_(idx, idx)], Atb[idx], rcond=None)[0]
            if np.all(s[idx] > 0.0):
                x = s
                break
            neg = idx[s[idx] <= 0.0]
            denom = x[neg] - s[neg]
            valid = np.abs(denom) > 1e-30
            alpha = float(np.min(x[neg][valid] / denom[valid])) if np.any(valid) else 0.0
            x = x + alpha * (s - x)
            P[x <= 1e-14] = False
        w = Atb - AtA @ x
    return np.maximum(x, 0.0)


def solve_nnls_fista(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 2000) -> np.ndarray:
    '''Nesterov accelerated projected gradient (FISTA) with adaptive restart & random-init power iter.'''
    A, b = _validate_nnls(A, b)
    n = A.shape[1]
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    AtA = A.T @ A
    Atb = A.T @ b
    v = np.random.default_rng(0).standard_normal(n)
    v /= max(float(np.linalg.norm(v)), 1e-12)
    for _ in range(18):
        v = AtA @ v
        nrm = float(np.linalg.norm(v))
        if nrm > 0.0:
            v /= nrm
    L = float(v @ (AtA @ v)) * 1.05 + 1e-12
    step = 1.0 / L
    x = np.zeros(n, dtype=np.float64)
    y = x.copy()
    t = 1.0
    for _ in range(max_iter):
        grad = AtA @ y - Atb
        x_next = np.maximum(y - step * grad, 0.0)
        dx = x_next - x
        if float(np.linalg.norm(dx)) <= tol * (1.0 + float(np.linalg.norm(x))):
            x = x_next
            break
        if float(np.dot(y - x_next, dx)) > 0.0:
            t = 1.0
            y = x_next.copy()
        else:
            t_next = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t * t))
            y = x_next + ((t - 1.0) / t_next) * dx
            t = t_next
        x = x_next
    return x


def solve_nnls_admm(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 1200) -> np.ndarray:
    '''ADMM with cached Cholesky factorization of (A^T A + rho I).'''
    A, b = _validate_nnls(A, b)
    n = A.shape[1]
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    AtA = A.T @ A
    Atb = A.T @ b
    rho = max(float(np.trace(AtA)) / max(n, 1) * 0.25, 1e-3)
    c_and_lower = cho_factor(AtA + rho * np.eye(n), lower=True)
    z = np.zeros(n, dtype=np.float64)
    u = np.zeros(n, dtype=np.float64)
    for _ in range(max_iter):
        x = cho_solve(c_and_lower, Atb + rho * (z - u))
        z_next = np.maximum(x + u, 0.0)
        u = u + x - z_next
        r_pri = float(np.linalg.norm(x - z_next))
        r_dual = float(rho * np.linalg.norm(z_next - z))
        z = z_next
        if r_pri <= tol * (1.0 + float(np.linalg.norm(z))) and r_dual <= tol * (1.0 + rho * float(np.linalg.norm(u))):
            break
    return z


def make_nnls_problem(m: int, n: int, sparsity: float, kappa_ata: float, seed: int):
    '''Constructs A with cond(A^T A) = kappa_ata (i.e. cond(A) = sqrt(kappa_ata)).'''
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.standard_normal((m, n)))
    V, _ = np.linalg.qr(rng.standard_normal((n, n)))
    s = np.geomspace(1.0, 1.0 / np.sqrt(kappa_ata), n)
    A = (U * s) @ V.T
    x_true = np.zeros(n, dtype=np.float64)
    active = rng.random(n) >= sparsity
    if not np.any(active):
        active[0] = True
    x_true[active] = rng.uniform(0.5, 3.0, size=int(np.sum(active)))
    b = A @ x_true + 0.05 * rng.standard_normal(m)
    return A, b


def kkt_violation(A: np.ndarray, b: np.ndarray, x: np.ndarray) -> float:
    if A.shape[1] == 0 or x.size == 0:
        return 0.0
    g = A.T @ (A @ x - b)
    neg_g = np.maximum(-g, 0.0)
    comp = np.abs(x * g)
    scale = max(float(np.linalg.norm(A.T @ b)), 1.0)
    return float(max(float(np.max(neg_g)), float(np.max(comp))) / scale)


SOLVERS = {
    "Lawson-Hanson (SciPy)": solve_nnls_lawson_hanson,
    "FNNLS (Bro-De Jong)": solve_nnls_fnnls,
    "FISTA-NNLS (Restart)": solve_nnls_fista,
    "ADMM-NNLS (Cholesky)": solve_nnls_admm,
}
