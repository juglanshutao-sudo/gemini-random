import numpy as np


def make_spd_matrix(n, gap=0.15, seed=0):
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        raise ValueError("n must be an integer >= 2")
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    # Top eigenvalue = 10.0, second = 10.0 * (1 - gap), rest decay linearly down to 1.0
    eigs = np.linspace(1.0, 10.0 * (1.0 - gap), n - 1)
    eigs = np.append(eigs, 10.0)
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, 10.0


def power_iteration(A, max_iter=300, tol=1e-10, seed=0):
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    lam = float(v @ (A @ v))
    for it in range(1, max_iter + 1):
        w = A @ v
        nrm = float(np.linalg.norm(w))
        if nrm == 0.0:
            return 0.0, v, it
        v = w / nrm
        lam_new = float(v @ (A @ v))
        if abs(lam_new - lam) < tol and float(np.linalg.norm(A @ v - lam_new * v)) < tol:
            return lam_new, v, it
        lam = lam_new
    return lam, v, max_iter


def shifted_inverse_iteration(A, shift, max_iter=150, tol=1e-10, seed=0):
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    M = A - shift * np.eye(n)
    # Pre-factorize LU/Cholesky via solve on fixed matrix (or reuse M)
    lam = float(v @ (A @ v))
    for it in range(1, max_iter + 1):
        try:
            w = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            return shift, v, it
        v = w / float(np.linalg.norm(w))
        lam_new = float(v @ (A @ v))
        if float(np.linalg.norm(A @ v - lam_new * v)) < tol:
            return lam_new, v, it
        lam = lam_new
    return lam, v, max_iter


def rayleigh_quotient_iteration(A, v0=None, max_iter=80, tol=1e-10, seed=0):
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    v = rng.standard_normal(n) if v0 is None else np.asarray(v0, dtype=np.float64).copy()
    v /= np.linalg.norm(v)
    # 3 power warmup steps to bias toward dominant eigenpair
    for _ in range(3):
        v = A @ v
        v /= np.linalg.norm(v)
    lam = float(v @ (A @ v))
    I = np.eye(n)
    for it in range(1, max_iter + 1):
        res = float(np.linalg.norm(A @ v - lam * v))
        if res < tol:
            return lam, v, it
        try:
            w = np.linalg.solve(A - lam * I, v)
        except np.linalg.LinAlgError:
            return lam, v, it
        v = w / float(np.linalg.norm(w))
        lam = float(v @ (A @ v))
    return lam, v, max_iter


def qr_iteration_wilkinson(A, max_iter=200, tol=1e-10):
    # Symmetric QR iteration with Wilkinson shift returning dominant eigenvalue
    T = np.asarray(A, dtype=np.float64).copy()
    n = T.shape[0]
    I = np.eye(n)
    for it in range(1, max_iter + 1):
        off = float(np.linalg.norm(T - np.diag(np.diag(T))))
        if off < tol * n:
            return float(np.max(np.diag(T))), it
        # Wilkinson shift from trailing 2x2
        d = 0.5 * (T[-2, -2] - T[-1, -1])
        b = T[-1, -2]
        sgn = 1.0 if d >= 0.0 else -1.0
        mu = T[-1, -1] - (b * b) / (abs(d) + np.sqrt(d * d + b * b) + 1e-15) * sgn
        Q, R = np.linalg.qr(T - mu * I)
        T = R @ Q + mu * I
    return float(np.max(np.diag(T))), max_iter
