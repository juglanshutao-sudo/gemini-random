from typing import List, Optional, Tuple
import numpy as np


def _active_row_mask(row_norms2: np.ndarray) -> np.ndarray:
    max_n2 = float(np.max(row_norms2)) if len(row_norms2) else 0.0
    if max_n2 <= 0.0:
        return np.zeros_like(row_norms2, dtype=bool)
    return row_norms2 > (1e-30 * max_n2)


def cyclic_kaczmarz(A: np.ndarray, b: np.ndarray, tol: float = 1e-6, max_sweeps: int = 200) -> Tuple[np.ndarray, int, List[float], bool]:
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    mask = _active_row_mask(row_norms2)
    if not np.any(mask):
        return x, 0, [float(np.linalg.norm(b))], False
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for sw in range(1, max_sweeps + 1):
        for i in range(m):
            if mask[i]:
                ai = A[i]
                x = x + ((b[i] - float(np.dot(ai, x))) / row_norms2[i]) * ai
        res = float(np.linalg.norm(A @ x - b) / bnorm)
        hist.append(res)
        if res < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def randomized_kaczmarz(A: np.ndarray, b: np.ndarray, tol: float = 1e-6, max_sweeps: int = 200, seed: int = 0) -> Tuple[np.ndarray, int, List[float], bool]:
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    mask = _active_row_mask(row_norms2)
    total = float(np.sum(row_norms2[mask]))
    if total <= 0.0:
        return x, 0, [float(np.linalg.norm(b))], False
    probs = np.where(mask, row_norms2 / total, 0.0)
    probs /= float(np.sum(probs))
    rng = np.random.default_rng(seed)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for sw in range(1, max_sweeps + 1):
        idxs = rng.choice(m, size=m, replace=True, p=probs)
        for i in idxs:
            if mask[i]:
                ai = A[i]
                x = x + ((b[i] - float(np.dot(ai, x))) / row_norms2[i]) * ai
        res = float(np.linalg.norm(A @ x - b) / bnorm)
        hist.append(res)
        if res < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def block_kaczmarz(A: np.ndarray, b: np.ndarray, block_size: int = 8, tol: float = 1e-6, max_sweeps: int = 200, seed: int = 0) -> Tuple[np.ndarray, int, List[float], bool]:
    """V2 fix (R1 #19, R2 #12): keep final partial block (no dropped rows) and scale ridge to trace(G)/b."""
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    mask = _active_row_mask(row_norms2)
    if not np.any(mask):
        return x, 0, [float(np.linalg.norm(b))], False
    rng = np.random.default_rng(seed)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for sw in range(1, max_sweeps + 1):
        perm = rng.permutation(m)
        for start in range(0, m, block_size):
            idx = perm[start : start + block_size]
            Ab = A[idx]
            bb = b[idx]
            G = Ab @ Ab.T
            scale = max(1e-30, float(np.trace(G)) / len(idx))
            G_reg = G + (1e-12 * scale) * np.eye(len(idx))
            r = bb - Ab @ x
            y = np.linalg.solve(G_reg, r)
            x = x + Ab.T @ y
        res = float(np.linalg.norm(A @ x - b) / bnorm)
        hist.append(res)
        if res < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False


def cimmino_solve(A: np.ndarray, b: np.ndarray, omega: Optional[float] = None, tol: float = 1e-6, max_sweeps: int = 200) -> Tuple[np.ndarray, int, List[float], bool]:
    """V2 fix (R1 #15, R2 #11): zero out skipped rows, divide by active count, and auto-calibrate relaxed step to 1.8 / lambda_max(P)."""
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    row_norms2 = np.sum(A * A, axis=1)
    mask = _active_row_mask(row_norms2)
    m_active = int(np.sum(mask))
    if m_active == 0:
        return x, 0, [float(np.linalg.norm(b))], False
    safe = np.where(mask, row_norms2, 1.0)
    if omega is None:
        # Calibrate relaxation to spectral radius of P = (1/m_active) A^T D^{-1} A
        A_act = A[mask]
        P = (A_act.T / row_norms2[mask]) @ A_act / m_active
        lam_max = float(np.max(np.linalg.eigvalsh(P)))
        omega_eff = 1.8 / max(1e-12, lam_max)
    else:
        omega_eff = float(omega)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for sw in range(1, max_sweeps + 1):
        scaled_res = np.where(mask, (b - A @ x) / safe, 0.0)
        x = x + (omega_eff / m_active) * (A.T @ scaled_res)
        res = float(np.linalg.norm(A @ x - b) / bnorm)
        hist.append(res)
        if not np.isfinite(res):
            return x, sw, hist, False
        if res < tol:
            return x, sw, hist, True
    return x, max_sweeps, hist, False
