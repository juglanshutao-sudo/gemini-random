import numpy as np


def _rel_res(A: np.ndarray, x: np.ndarray, b: np.ndarray, b_norm: float) -> float:
    return float(np.linalg.norm(A @ x - b) / max(1e-15, b_norm))


def jacobi_solve(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 800):
    n = len(b)
    x = np.zeros(n, dtype=float)
    D = np.diag(A)
    R = A - np.diag(D)
    b_norm = float(np.linalg.norm(b))
    hist = [_rel_res(A, x, b, b_norm)]
    for it in range(1, max_iter + 1):
        x = (b - R @ x) / D
        r = _rel_res(A, x, b, b_norm)
        hist.append(r)
        if r < tol:
            return x, it, hist, True
    return x, max_iter, hist, False


def gauss_seidel_solve(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 800):
    return sor_solve(A, b, omega=1.0, tol=tol, max_iter=max_iter)


def sor_solve(A: np.ndarray, b: np.ndarray, omega: float = 1.5, tol: float = 1e-8, max_iter: int = 800):
    n = len(b)
    x = np.zeros(n, dtype=float)
    b_norm = float(np.linalg.norm(b))
    hist = [_rel_res(A, x, b, b_norm)]
    for it in range(1, max_iter + 1):
        for i in range(n):
            s = float(np.dot(A[i, :i], x[:i]) + np.dot(A[i, i + 1:], x[i + 1:]))
            x[i] = (1.0 - omega) * x[i] + (omega / A[i, i]) * (b[i] - s)
        r = _rel_res(A, x, b, b_norm)
        hist.append(r)
        if r < tol:
            return x, it, hist, True
    return x, max_iter, hist, False


def ssor_solve(A: np.ndarray, b: np.ndarray, omega: float = 1.5, tol: float = 1e-8, max_iter: int = 800):
    n = len(b)
    x = np.zeros(n, dtype=float)
    b_norm = float(np.linalg.norm(b))
    hist = [_rel_res(A, x, b, b_norm)]
    for it in range(1, max_iter + 1):
        # Forward sweep
        for i in range(n):
            s = float(np.dot(A[i, :i], x[:i]) + np.dot(A[i, i + 1:], x[i + 1:]))
            x[i] = (1.0 - omega) * x[i] + (omega / A[i, i]) * (b[i] - s)
        # Backward sweep
        for i in range(n - 1, -1, -1):
            s = float(np.dot(A[i, :i], x[:i]) + np.dot(A[i, i + 1:], x[i + 1:]))
            x[i] = (1.0 - omega) * x[i] + (omega / A[i, i]) * (b[i] - s)
        r = _rel_res(A, x, b, b_norm)
        hist.append(r)
        if r < tol:
            return x, it, hist, True
    return x, max_iter, hist, False


def optimal_sor_omega(A: np.ndarray) -> float:
    D_inv = np.diag(1.0 / np.diag(A))
    B_J = np.eye(A.shape[0]) - D_inv @ A
    rho = float(np.max(np.abs(np.linalg.eigvals(B_J))))
    rho = min(rho, 0.999)
    return float(2.0 / (1.0 + np.sqrt(max(1e-12, 1.0 - rho * rho))))
