import numpy as np


def cyclic_kaczmarz(A: np.ndarray, b: np.ndarray, tol: float = 1e-6, max_sweeps: int = 200):
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    b_norm = max(1e-15, float(np.linalg.norm(b)))
    hist = [float(np.linalg.norm(A @ x - b) / b_norm)]
    for sw in range(1, max_sweeps + 1):
        for i in range(m):
            if row_norms2[i] > 1e-15:
                ai = A[i]
                x = x + ((b[i] - float(np.dot(ai, x))) / row_norms2[i]) * ai
        r = float(np.linalg.norm(A @ x - b) / b_norm)
        hist.append(r)
        if r < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def randomized_kaczmarz(A: np.ndarray, b: np.ndarray, tol: float = 1e-6, max_sweeps: int = 200, seed: int = 0):
    m, n = A.shape
    rng = np.random.default_rng(seed)
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    probs = row_norms2 / max(1e-15, float(np.sum(row_norms2)))
    b_norm = max(1e-15, float(np.linalg.norm(b)))
    hist = [float(np.linalg.norm(A @ x - b) / b_norm)]
    for sw in range(1, max_sweeps + 1):
        idxs = rng.choice(m, size=m, replace=True, p=probs)
        for i in idxs:
            ai = A[i]
            x = x + ((b[i] - float(np.dot(ai, x))) / row_norms2[i]) * ai
        r = float(np.linalg.norm(A @ x - b) / b_norm)
        hist.append(r)
        if r < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def block_kaczmarz(A: np.ndarray, b: np.ndarray, block_size: int = 8, tol: float = 1e-6, max_sweeps: int = 200, seed: int = 0):
    m, n = A.shape
    rng = np.random.default_rng(seed)
    x = np.zeros(n, dtype=float)
    n_blocks = max(1, m // block_size)
    b_norm = max(1e-15, float(np.linalg.norm(b)))
    hist = [float(np.linalg.norm(A @ x - b) / b_norm)]
    for sw in range(1, max_sweeps + 1):
        perm = rng.permutation(m)
        for k in range(n_blocks):
            idx = perm[k * block_size:(k + 1) * block_size]
            Ab = A[idx]
            res = b[idx] - Ab @ x
            # Minimum-norm update Ab^T (Ab Ab^T)^+ res
            G = Ab @ Ab.T + 1e-12 * np.eye(len(idx))
            x = x + Ab.T @ np.linalg.solve(G, res)
        r = float(np.linalg.norm(A @ x - b) / b_norm)
        hist.append(r)
        if r < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def cimmino_solve(A: np.ndarray, b: np.ndarray, omega: float = 1.8, tol: float = 1e-6, max_sweeps: int = 200):
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    safe = np.where(row_norms2 > 1e-15, row_norms2, 1.0)
    b_norm = max(1e-15, float(np.linalg.norm(b)))
    hist = [float(np.linalg.norm(A @ x - b) / b_norm)]
    # Average weighted reflections scaled by m / trace-equivalent step
    for sw in range(1, max_sweeps + 1):
        res = (b - A @ x) / safe
        x = x + (omega / m) * (A.T @ res)
        r = float(np.linalg.norm(A @ x - b) / b_norm)
        hist.append(r)
        if r < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False
