import numpy as np


def back_substitution(R: np.ndarray, y: np.ndarray) -> np.ndarray:
    n = R.shape[1]
    x = np.zeros(n, dtype=float)
    for i in range(n - 1, -1, -1):
        denom = R[i, i]
        if abs(denom) < 1e-15:
            denom = 1e-15 if denom >= 0 else -1e-15
        x[i] = (y[i] - np.dot(R[i, i + 1:], x[i + 1:])) / denom
    return x


def solve_normal_eq(A: np.ndarray, b: np.ndarray):
    ATA = A.T @ A
    ATb = A.T @ b
    try:
        L = np.linalg.cholesky(ATA)
        y = np.linalg.solve(L, ATb)
        x = np.linalg.solve(L.T, y)
        return x, np.nan, True
    except np.linalg.LinAlgError:
        x = np.linalg.lstsq(ATA, ATb, rcond=None)[0]
        return x, np.nan, False


def qr_cgs(A: np.ndarray):
    m, n = A.shape
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    for j in range(n):
        v = A[:, j].copy()
        for i in range(j):
            R[i, j] = float(np.dot(Q[:, i], A[:, j]))
            v = v - R[i, j] * Q[:, i]
        R[j, j] = float(np.linalg.norm(v))
        if R[j, j] > 1e-15:
            Q[:, j] = v / R[j, j]
    return Q, R


def qr_mgs(A: np.ndarray):
    m, n = A.shape
    V = A.astype(float).copy()
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    for i in range(n):
        R[i, i] = float(np.linalg.norm(V[:, i]))
        if R[i, i] > 1e-15:
            Q[:, i] = V[:, i] / R[i, i]
        for j in range(i + 1, n):
            R[i, j] = float(np.dot(Q[:, i], V[:, j]))
            V[:, j] = V[:, j] - R[i, j] * Q[:, i]
    return Q, R


def qr_householder(A: np.ndarray):
    m, n = A.shape
    R = A.astype(float).copy()
    Q = np.eye(m, dtype=float)
    for k in range(n):
        x = R[k:, k]
        norm_x = float(np.linalg.norm(x))
        if norm_x < 1e-15:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        v = x.copy()
        v[0] += sign * norm_x
        v = v / float(np.linalg.norm(v))
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        Q[:, k:] -= 2.0 * np.outer(Q[:, k:] @ v, v)
    return Q[:, :n], R[:n, :n]


def solve_via_qr(qr_fn, A: np.ndarray, b: np.ndarray):
    Q, R = qr_fn(A)
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(A.shape[1]), ord=2))
    x = back_substitution(R, Q.T @ b)
    return x, orth_err, True
