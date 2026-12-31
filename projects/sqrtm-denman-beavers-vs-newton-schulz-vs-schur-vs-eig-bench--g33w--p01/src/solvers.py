from dataclasses import dataclass
from typing import Tuple
import time
import numpy as np
from scipy.linalg import schur


@dataclass
class SqrtmResult:
    method: str
    X: np.ndarray
    rel_residual: float
    iters: int
    wall_ms: float
    converged: bool
    is_direct: bool = False
    non_finite: bool = False


def _validate_matrix(A: np.ndarray) -> np.ndarray:
    arr = np.asarray(A)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] == 0:
        raise ValueError("Input must be a non-empty square 2D matrix.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Input matrix contains non-finite values.")
    return arr.astype(np.complex128 if np.iscomplexobj(arr) else np.float64, copy=False)


def _rel_res(A: np.ndarray, X: np.ndarray) -> Tuple[float, bool]:
    if not np.all(np.isfinite(X)):
        return float("nan"), True
    denom = float(np.linalg.norm(A, "fro"))
    if denom == 0.0:
        return float(np.linalg.norm(X @ X - A, "fro")), False
    val = float(np.linalg.norm(X @ X - A, "fro") / denom)
    if not np.isfinite(val):
        return float("nan"), True
    return val, False


def _maybe_real(X_c: np.ndarray, orig_is_complex: bool) -> np.ndarray:
    if orig_is_complex:
        return X_c
    scale = max(float(np.max(np.abs(X_c))), 1e-300)
    if float(np.max(np.abs(X_c.imag))) <= 1e-10 * scale:
        return X_c.real
    return X_c


def denman_beavers_sqrtm(
    A: np.ndarray, scaled: bool = False, tol: float = 1e-10, max_iter: int = 80
) -> SqrtmResult:
    A_arr = _validate_matrix(A)
    n = A_arr.shape[0]
    name = "ScaledDB" if scaled else "DenmanBeavers"
    t0 = time.perf_counter()
    Y = A_arr.copy()
    Z = np.eye(n, dtype=A_arr.dtype)
    iters = 0
    failed = False
    for k in range(1, max_iter + 1):
        iters = k
        try:
            if scaled and not np.iscomplexobj(Y):
                sign_y, logdet_y = np.linalg.slogdet(Y)
                sign_z, logdet_z = np.linalg.slogdet(Z)
                if (
                    sign_y > 0.0
                    and sign_z > 0.0
                    and np.isfinite(logdet_y)
                    and np.isfinite(logdet_z)
                ):
                    gamma = float(np.exp(-0.5 * (logdet_y + logdet_z) / n))
                    gamma = float(np.clip(gamma, 1e-6, 1e6))
                else:
                    gamma = 1.0
            else:
                gamma = 1.0
            Y_s = gamma * Y
            Z_s = gamma * Z
            eye_n = np.eye(n, dtype=Y_s.dtype)
            inv_Z = np.linalg.solve(Z_s, eye_n)
            inv_Y = np.linalg.solve(Y_s, eye_n)
        except np.linalg.LinAlgError:
            failed = True
            break
        Y_next = 0.5 * (Y_s + inv_Z)
        Z_next = 0.5 * (Z_s + inv_Y)
        if not (np.all(np.isfinite(Y_next)) and np.all(np.isfinite(Z_next))):
            failed = True
            break
        diff = float(np.linalg.norm(Y_next - Y, "fro") / max(float(np.linalg.norm(Y_next, "fro")), 1e-30))
        Y, Z = Y_next, Z_next
        if diff < tol:
            break
    wall_ms = (time.perf_counter() - t0) * 1000.0
    rr, nf = _rel_res(A_arr, Y)
    conv = (not failed) and (not nf) and (rr < 1e-6)
    return SqrtmResult(name, Y, rr, iters, wall_ms, conv, is_direct=False, non_finite=nf or failed)


def newton_schulz_sqrtm(A: np.ndarray, tol: float = 1e-10, max_iter: int = 120) -> SqrtmResult:
    A_arr = _validate_matrix(A)
    n = A_arr.shape[0]
    t0 = time.perf_counter()
    max_abs = float(np.max(np.abs(A_arr)))
    if max_abs == 0.0:
        wall_ms = (time.perf_counter() - t0) * 1000.0
        return SqrtmResult("NewtonSchulz", np.zeros_like(A_arr), 0.0, 0, wall_ms, True, is_direct=False)
    A_normed = A_arr / max_abs
    fro_normed = float(np.linalg.norm(A_normed, "fro"))
    scale = max_abs * max(fro_normed, 1e-300)
    Y = A_normed / max(fro_normed, 1e-300)
    Z = np.eye(n, dtype=A_arr.dtype)
    I3 = 3.0 * np.eye(n, dtype=A_arr.dtype)
    iters = 0
    failed = False
    for k in range(1, max_iter + 1):
        iters = k
        T = 0.5 * (I3 - Z @ Y)
        Y_next = Y @ T
        Z_next = T @ Z
        if not (np.all(np.isfinite(Y_next)) and np.all(np.isfinite(Z_next))):
            failed = True
            break
        diff = float(np.linalg.norm(Y_next - Y, "fro") / max(float(np.linalg.norm(Y_next, "fro")), 1e-30))
        Y, Z = Y_next, Z_next
        if diff < tol:
            break
    X = Y * np.sqrt(scale)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    rr, nf = _rel_res(A_arr, X)
    conv = (not failed) and (not nf) and (rr < 1e-6)
    return SqrtmResult("NewtonSchulz", X, rr, iters, wall_ms, conv, is_direct=False, non_finite=nf or failed)


def schur_bjorck_sqrtm(A: np.ndarray) -> SqrtmResult:
    A_arr = _validate_matrix(A)
    orig_complex = np.iscomplexobj(A_arr)
    n = A_arr.shape[0]
    t0 = time.perf_counter()
    T, Q = schur(A_arr, output="complex")
    U = np.zeros((n, n), dtype=np.complex128)
    for i in range(n):
        U[i, i] = np.sqrt(T[i, i])
    singular = False
    for step in range(1, n):
        for i in range(n - step):
            j = i + step
            s = T[i, j] - np.dot(U[i, i + 1 : j], U[i + 1 : j, j])
            denom = U[i, i] + U[j, j]
            thresh = 1e-14 * max(abs(U[i, i]) + abs(U[j, j]), 1.0)
            if abs(denom) < thresh:
                if abs(s) > thresh:
                    singular = True
                U[i, j] = 0.0
            else:
                U[i, j] = s / denom
    X_c = Q @ U @ Q.conj().T
    X = _maybe_real(X_c, orig_complex)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    rr, nf = _rel_res(A_arr, X)
    conv = (not singular) and (not nf) and (rr < 1e-6)
    return SqrtmResult("SchurBjorck", X, rr, 1, wall_ms, conv, is_direct=True, non_finite=nf)


def eig_sqrtm(A: np.ndarray) -> SqrtmResult:
    A_arr = _validate_matrix(A)
    orig_complex = np.iscomplexobj(A_arr)
    t0 = time.perf_counter()
    failed = False
    is_sym = (not orig_complex) and bool(np.allclose(A_arr, A_arr.T, rtol=1e-12, atol=1e-14))
    try:
        if is_sym:
            w, V = np.linalg.eigh(A_arr)
            if np.min(w) >= 0.0:
                X = (V * np.sqrt(w)) @ V.T
            else:
                X_c = (V * np.sqrt(w.astype(np.complex128))) @ V.T
                X = _maybe_real(X_c, orig_complex)
        else:
            w, V = np.linalg.eig(A_arr)
            sqw = np.sqrt(w.astype(np.complex128))
            X_c = np.linalg.solve(V.T, (V * sqw).T).T
            X = _maybe_real(X_c, orig_complex)
    except np.linalg.LinAlgError:
        failed = True
        X = np.full_like(A_arr, np.nan)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    rr, nf = _rel_res(A_arr, X)
    conv = (not failed) and (not nf) and (rr < 1e-6)
    return SqrtmResult("EigDecomp", X, rr, 1, wall_ms, conv, is_direct=True, non_finite=nf or failed)


def generate_test_matrix(regime: str, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    if regime == "SPD_WellCond":
        eigs = np.geomspace(1.0, 10.0, n)
        return Q @ np.diag(eigs) @ Q.T
    if regime == "SPD_IllCond_1e4":
        eigs = np.geomspace(1.0, 1e4, n)
        return Q @ np.diag(eigs) @ Q.T
    if regime == "NearSingular_1e8":
        eigs = np.geomspace(1e-4, 1e4, n)
        return Q @ np.diag(eigs) @ Q.T
    if regime == "NonNormal_JordanPert":
        D = np.diag(np.geomspace(1.0, 20.0, n))
        U = np.diag(np.ones(n - 1) * 1.2, k=1) + 0.35 * np.triu(rng.standard_normal((n, n)), k=2)
        return Q @ (D + U) @ Q.T
    raise ValueError(f"Unknown regime: {regime}")
