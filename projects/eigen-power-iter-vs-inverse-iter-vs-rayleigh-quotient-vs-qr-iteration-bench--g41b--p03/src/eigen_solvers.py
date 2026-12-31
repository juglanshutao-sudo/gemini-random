import numpy as np


def make_spd_matrix(n: int, gap: float, seed: int) -> tuple[np.ndarray, float]:
    """Generate a random symmetric positive-definite matrix with lambda_1=10 and lambda_2=10*(1-gap)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        raise ValueError("n must be an integer >= 2")
    if not (0.0 < gap < 0.9):
        raise ValueError("gap must be in (0, 0.9)")
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    lam2 = 10.0 * (1.0 - gap)
    if n == 2:
        eigs = np.array([lam2, 10.0], dtype=np.float64)
    else:
        eigs = np.concatenate([np.linspace(1.0, lam2, n - 1), [10.0]])
    A = Q @ np.diag(eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, 10.0


def _relative_residual(A: np.ndarray, v: np.ndarray, lam: float, norm_A: float) -> float:
    return float(np.linalg.norm(A @ v - lam * v) / max(norm_A, 1e-15))


def power_iteration(A: np.ndarray, max_iter: int = 1200, tol: float = 1e-10, seed: int = 0):
    n = A.shape[0]
    norm_A = float(np.linalg.norm(A, "fro"))
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    if norm_A == 0.0:
        return 0.0, v, 0, True
    lam = float(v @ (A @ v))
    for it in range(1, max_iter + 1):
        w = A @ v
        nrm = float(np.linalg.norm(w))
        if nrm == 0.0:
            return 0.0, v, it, True
        v = w / nrm
        lam = float(v @ (A @ v))
        if _relative_residual(A, v, lam, norm_A) < tol:
            return lam, v, it, True
    return lam, v, max_iter, False


def _solve_nullspace(M: np.ndarray) -> np.ndarray:
    _, _, vt = np.linalg.svd(M)
    v = vt[-1]
    nrm = float(np.linalg.norm(v))
    return v / nrm if nrm > 0 else v


def shifted_inverse_iteration(A: np.ndarray, shift: float, max_iter: int = 300, tol: float = 1e-10, seed: int = 0):
    """Shifted inverse iteration with pre-factorized Cholesky (SPD) or LU/SVD fallback."""
    n = A.shape[0]
    norm_A = float(np.linalg.norm(A, "fro"))
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    if norm_A == 0.0:
        return 0.0, v, 0, True

    M = shift * np.eye(n) - A
    # Pre-factorize once via Cholesky when shift*I - A is SPD; else fallback to eig/SVD
    use_chol = False
    L = None
    try:
        L = np.linalg.cholesky(M)
        use_chol = True
    except np.linalg.LinAlgError:
        use_chol = False

    lam = float(v @ (A @ v))
    for it in range(1, max_iter + 1):
        try:
            if use_chol:
                y = np.linalg.solve(L, v)
                w = np.linalg.solve(L.T, y)
            else:
                w = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            v = _solve_nullspace(M)
            lam = float(v @ (A @ v))
            return lam, v, it, _relative_residual(A, v, lam, norm_A) < tol
        nrm = float(np.linalg.norm(w))
        if not np.isfinite(nrm) or nrm == 0.0:
            v = _solve_nullspace(M)
            lam = float(v @ (A @ v))
            return lam, v, it, _relative_residual(A, v, lam, norm_A) < tol
        v = w / nrm
        lam = float(v @ (A @ v))
        if _relative_residual(A, v, lam, norm_A) < tol:
            return lam, v, it, True
    return lam, v, max_iter, False


def rayleigh_quotient_iteration(A: np.ndarray, max_iter: int = 40, tol: float = 1e-10, seed: int = 0, shift_hint: float | None = None):
    """Dominant-targeted Rayleigh Quotient Iteration (cubic local convergence)."""
    n = A.shape[0]
    norm_A = float(np.linalg.norm(A, "fro"))
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    if norm_A == 0.0:
        return 0.0, v, 0, True

    # Warmup into dominant eigenpair basin (via 2 shifted inverse steps if shift_hint given, else power steps)
    if shift_hint is not None:
        M0 = shift_hint * np.eye(n) - A
        try:
            L0 = np.linalg.cholesky(M0)
            for _ in range(3):
                y = np.linalg.solve(L0, v)
                w = np.linalg.solve(L0.T, y)
                nrm = float(np.linalg.norm(w))
                if nrm == 0.0:
                    return 0.0, v, 0, True
                v = w / nrm
        except np.linalg.LinAlgError:
            pass
    else:
        for _ in range(10):
            w = A @ v
            nrm = float(np.linalg.norm(w))
            if nrm == 0.0:
                return 0.0, v, 0, True
            v = w / nrm

    lam = float(v @ (A @ v))
    for it in range(1, max_iter + 1):
        if _relative_residual(A, v, lam, norm_A) < tol:
            return lam, v, it, True
        M = A - lam * np.eye(n)
        try:
            w = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            v = _solve_nullspace(M)
            lam = float(v @ (A @ v))
            return lam, v, it, True
        nrm = float(np.linalg.norm(w))
        if not np.isfinite(nrm) or nrm == 0.0:
            return lam, v, it, True
        v = w / nrm
        lam = float(v @ (A @ v))
        if _relative_residual(A, v, lam, norm_A) < tol:
            return lam, v, it, True
    return lam, v, max_iter, False


def _householder_tridiag(A: np.ndarray) -> np.ndarray:
    """Reduce real symmetric matrix A to symmetric tridiagonal form T."""
    T = np.array(A, dtype=np.float64, copy=True)
    n = T.shape[0]
    for k in range(n - 2):
        x = T[k + 1 :, k]
        norm_x = float(np.linalg.norm(x))
        if norm_x == 0.0:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        u = x.copy()
        u[0] += sign * norm_x
        u /= np.linalg.norm(u)
        sub = T[k + 1 :, k + 1 :]
        p = 2.0 * (sub @ u)
        q = p - float(u @ p) * u
        T[k + 1 :, k + 1 :] = sub - np.outer(u, q) - np.outer(q, u)
        T[k + 1, k] = -sign * norm_x
        T[k, k + 1] = -sign * norm_x
        T[k + 2 :, k] = 0.0
        T[k, k + 2 :] = 0.0
    return T


def qr_iteration_wilkinson(A: np.ndarray, max_iter: int = 800, tol: float = 1e-10):
    """Full-spectrum symmetric QR iteration with Householder tridiagonalization & active-block Wilkinson deflation."""
    n = A.shape[0]
    if n == 1:
        return float(A[0, 0]), 0, True
    T = _householder_tridiag(A)
    eigs = np.empty(n, dtype=np.float64)
    m = n
    total_iters = 0
    while m > 1 and total_iters < max_iter:
        # Deflate converged trailing eigenvalues
        while m > 1 and abs(T[m - 1, m - 2]) <= tol * (abs(T[m - 2, m - 2]) + abs(T[m - 1, m - 1]) + 1e-15):
            eigs[m - 1] = T[m - 1, m - 1]
            m -= 1
        if m <= 1:
            break
        # Wilkinson shift on active trailing 2x2 block
        a = T[m - 2, m - 2]
        b = T[m - 2, m - 1]
        c = T[m - 1, m - 1]
        d = 0.5 * (a - c)
        sgn = 1.0 if d >= 0.0 else -1.0
        denom = abs(d) + float(np.hypot(d, b))
        mu = c - (sgn * b * b) / denom if denom > 0.0 else c
        sub = T[:m, :m]
        Q, R = np.linalg.qr(sub - mu * np.eye(m))
        T[:m, :m] = R @ Q + mu * np.eye(m)
        total_iters += 1
    if m == 1:
        eigs[0] = T[0, 0]
        return float(np.max(eigs)), total_iters, True
    eigs[:m] = np.diag(T[:m, :m])
    return float(np.max(eigs)), total_iters, False
