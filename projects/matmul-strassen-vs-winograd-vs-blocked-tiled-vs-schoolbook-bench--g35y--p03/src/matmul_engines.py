"""Dense Matrix Multiplication 4-Method Engine: Schoolbook, Cache-Blocked Tiled, Strassen, Strassen-Winograd."""
from __future__ import annotations
import numpy as np


def _pad_pow2(A: np.ndarray, B: np.ndarray):
    n = A.shape[0]
    m = 1 << (n - 1).bit_length()
    if m == n:
        return A, B, n
    Ap = np.zeros((m, m), dtype=np.float64)
    Bp = np.zeros((m, m), dtype=np.float64)
    Ap[:n, :n] = A
    Bp[:n, :n] = B
    return Ap, Bp, n


def matmul_schoolbook(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Pure-NumPy outer-product loop schoolbook O(N^3) baseline (no BLAS GEMM shortcut)."""
    A = np.asarray(A, dtype=np.float64)
    B = np.asarray(B, dtype=np.float64)
    n = A.shape[0]
    C = np.zeros((n, n), dtype=np.float64)
    for k in range(n):
        C += np.outer(A[:, k], B[k, :])
    return C


def matmul_blocked_tiled(A: np.ndarray, B: np.ndarray, bs: int = 32) -> np.ndarray:
    """Cache-blocked tiled O(N^3) multiplication using bs x bs sub-blocks."""
    A = np.asarray(A, dtype=np.float64)
    B = np.asarray(B, dtype=np.float64)
    n = A.shape[0]
    C = np.zeros((n, n), dtype=np.float64)
    for i in range(0, n, bs):
        i2 = min(i + bs, n)
        for k in range(0, n, bs):
            k2 = min(k + bs, n)
            Aik = A[i:i2, k:k2]
            for j in range(0, n, bs):
                j2 = min(j + bs, n)
                C[i:i2, j:j2] += Aik @ B[k:k2, j:j2]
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
    """Classical Strassen (7 mults, 18 adds) with tuned BLAS leaf cutoff."""
    Ap, Bp, n = _pad_pow2(np.asarray(A, dtype=np.float64), np.asarray(B, dtype=np.float64))
    return _strassen_rec(Ap, Bp, leaf)[:n, :n]


def _winograd_rec(A: np.ndarray, B: np.ndarray, leaf: int) -> np.ndarray:
    n = A.shape[0]
    if n <= leaf:
        return A @ B
    mid = n // 2
    A11, A12, A21, A22 = A[:mid, :mid], A[:mid, mid:], A[mid:, :mid], A[mid:, mid:]
    B11, B12, B21, B22 = B[:mid, :mid], B[:mid, mid:], B[mid:, :mid], B[mid:, mid:]
    S1 = A21 + A22
    S2 = S1 - A11
    S3 = A11 - A21
    S4 = A12 - S2
    T1 = B12 - B11
    T2 = B22 - T1
    T3 = B22 - B12
    T4 = T2 - B21
    P1 = _winograd_rec(A11, B11, leaf)
    P2 = _winograd_rec(A12, B21, leaf)
    P3 = _winograd_rec(S4, B22, leaf)
    P4 = _winograd_rec(A22, T4, leaf)
    P5 = _winograd_rec(S1, T1, leaf)
    P6 = _winograd_rec(S2, T2, leaf)
    P7 = _winograd_rec(S3, T3, leaf)
    U1 = P1 + P2
    U2 = P1 + P6
    U3 = U2 + P7
    U4 = U2 + P5
    U5 = U4 + P3
    U6 = U3 - P4
    U7 = U3 + P5
    C = np.empty((n, n), dtype=np.float64)
    C[:mid, :mid] = U1
    C[:mid, mid:] = U5
    C[mid:, :mid] = U6
    C[mid:, mid:] = U7
    return C


def matmul_winograd(A: np.ndarray, B: np.ndarray, leaf: int = 32) -> np.ndarray:
    """Strassen-Winograd variant (7 mults, 15 adds) with tuned leaf cutoff."""
    Ap, Bp, n = _pad_pow2(np.asarray(A, dtype=np.float64), np.asarray(B, dtype=np.float64))
    return _winograd_rec(Ap, Bp, leaf)[:n, :n]


ENGINES = {
    "Schoolbook Outer-Loop": matmul_schoolbook,
    "Blocked Tiled (bs=32)": matmul_blocked_tiled,
    "Strassen (18 adds)": matmul_strassen,
    "Winograd (15 adds)": matmul_winograd,
}
