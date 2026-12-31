"""Dense Matrix Multiplication Engine (V2: general (m,k)@(k,p) shapes + BLAS baseline)."""
from __future__ import annotations
import numpy as np


def _validate_ab(A: np.ndarray, B: np.ndarray):
    A = np.asarray(A, dtype=np.float64)
    B = np.asarray(B, dtype=np.float64)
    if A.ndim != 2 or B.ndim != 2 or A.shape[1] != B.shape[0]:
        raise ValueError(f"Incompatible shapes for matmul: {A.shape} and {B.shape}")
    return A, B


def _pad_pow2_general(A: np.ndarray, B: np.ndarray):
    m, k = A.shape
    _, p = B.shape
    dim = max(m, k, p)
    s = 1 << (max(1, dim) - 1).bit_length()
    if m == s and k == s and p == s:
        return A, B, m, p
    Ap = np.zeros((s, s), dtype=np.float64)
    Bp = np.zeros((s, s), dtype=np.float64)
    Ap[:m, :k] = A
    Bp[:k, :p] = B
    return Ap, Bp, m, p


def matmul_blas(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    A, B = _validate_ab(A, B)
    return A @ B


def matmul_schoolbook(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    A, B = _validate_ab(A, B)
    m, k = A.shape
    _, p = B.shape
    C = np.zeros((m, p), dtype=np.float64)
    for t in range(k):
        C += np.outer(A[:, t], B[t, :])
    return C


def matmul_blocked_tiled(A: np.ndarray, B: np.ndarray, bs: int = 32) -> np.ndarray:
    A, B = _validate_ab(A, B)
    m, k = A.shape
    _, p = B.shape
    C = np.zeros((m, p), dtype=np.float64)
    for i in range(0, m, bs):
        i2 = min(i + bs, m)
        for t in range(0, k, bs):
            t2 = min(t + bs, k)
            Ait = A[i:i2, t:t2]
            for j in range(0, p, bs):
                j2 = min(j + bs, p)
                C[i:i2, j:j2] += Ait @ B[t:t2, j:j2]
    return C


def _strassen_rec(A: np.ndarray, B: np.ndarray, leaf: int) -> np.ndarray:
    n = A.shape[0]
    if n <= leaf:
        return A @ B
    mid = n // 2
    A11, A12, A21, A22 = A[:mid, :mid], A[:mid, mid:], A[mid:, :mid], A[mid:, mid:]
    B11, B12, B21, B22 = B[:mid, :mid], B[:mid, mid:], B[mid:, :mid], B[mid:, mid:]
    M1 = _strassen_rec(A11 + A22, B11 + B22, leaf)
    M2 = _strassen_rec(A21 + A22, B11, leaf)
    M3 = _strassen_rec(A11, B12 - B22, leaf)
    M4 = _strassen_rec(A22, B21 - B11, leaf)
    M5 = _strassen_rec(A11 + A12, B22, leaf)
    M6 = _strassen_rec(A21 - A11, B11 + B12, leaf)
    M7 = _strassen_rec(A12 - A22, B21 + B22, leaf)
    C = np.empty((n, n), dtype=np.float64)
    C[:mid, :mid] = M1 + M4 - M5 + M7
    C[:mid, mid:] = M3 + M5
    C[mid:, :mid] = M2 + M4
    C[mid:, mid:] = M1 - M2 + M3 + M6
    return C


def matmul_strassen(A: np.ndarray, B: np.ndarray, leaf: int = 32) -> np.ndarray:
    A, B = _validate_ab(A, B)
    Ap, Bp, m, p = _pad_pow2_general(A, B)
    return _strassen_rec(Ap, Bp, leaf)[:m, :p]


def _winograd_rec(A: np.ndarray, B: np.ndarray, leaf: int) -> np.ndarray:
    n = A.shape[0]
    if n <= leaf:
        return A @ B
    mid = n // 2
    A11, A12, A21, A22 = A[:mid, :mid], A[:mid, mid:], A[mid:, :mid], A[mid:, mid:]
    B11, B12, B21, B22 = B[:mid, :mid], B[:mid, mid:], B[mid:, :mid], B[mid:, mid:]
    S1 = A21 + A22; S2 = S1 - A11; S3 = A11 - A21; S4 = A12 - S2
    T1 = B12 - B11; T2 = B22 - T1; T3 = B22 - B12; T4 = T2 - B21
    P1 = _winograd_rec(A11, B11, leaf)
    P2 = _winograd_rec(A12, B21, leaf)
    P3 = _winograd_rec(S4, B22, leaf)
    P4 = _winograd_rec(A22, T4, leaf)
    P5 = _winograd_rec(S1, T1, leaf)
    P6 = _winograd_rec(S2, T2, leaf)
    P7 = _winograd_rec(S3, T3, leaf)
    U1 = P1 + P2; U2 = P1 + P6; U3 = U2 + P7; U4 = U2 + P5
    U5 = U4 + P3; U6 = U3 - P4; U7 = U3 + P5
    C = np.empty((n, n), dtype=np.float64)
    C[:mid, :mid] = U1; C[:mid, mid:] = U5; C[mid:, :mid] = U6; C[mid:, mid:] = U7
    return C


def matmul_winograd(A: np.ndarray, B: np.ndarray, leaf: int = 32) -> np.ndarray:
    A, B = _validate_ab(A, B)
    Ap, Bp, m, p = _pad_pow2_general(A, B)
    return _winograd_rec(Ap, Bp, leaf)[:m, :p]


ENGINES = {
    "Schoolbook Outer-Loop": matmul_schoolbook,
    "Blocked Tiled (bs=32)": matmul_blocked_tiled,
    "Strassen (leaf=32)": matmul_strassen,
    "Winograd (leaf=32)": matmul_winograd,
    "NumPy BLAS (A @ B)": matmul_blas,
}
