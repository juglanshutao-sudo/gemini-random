"""Four Matrix Determinant algorithms: LU Partial Pivoting, Bareiss Fraction-Free Exact Integer, QR Householder, Cholesky (SPD)."""

from __future__ import annotations

import math
from typing import Sequence


def _validate_square(mat: Sequence[Sequence[float | int]]) -> int:
    n = len(mat)
    if n == 0 or any(len(row) != n for row in mat):
        raise ValueError("Matrix must be non-empty and square")
    return n


def det_lu_pivot(mat: Sequence[Sequence[float | int]]) -> float:
    n = _validate_square(mat)
    a = [[float(v) for v in row] for row in mat]
    sign = 1.0
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) == 0.0:
            return 0.0
        if piv != k:
            a[k], a[piv] = a[piv], a[k]
            sign = -sign
        ak = a[k]
        akk = ak[k]
        for i in range(k + 1, n):
            ai = a[i]
            factor = ai[k] / akk
            for j in range(k + 1, n):
                ai[j] -= factor * ak[j]
    det = sign
    for i in range(n):
        det *= a[i][i]
    return det


def det_bareiss_exact(mat: Sequence[Sequence[int]]) -> int:
    """Fraction-free exact integer determinant via Bareiss algorithm (zero rounding error)."""
    n = _validate_square(mat)
    a = [[int(v) for v in row] for row in mat]
    sign = 1
    prev_pivot = 1
    for k in range(n - 1):
        if a[k][k] == 0:
            swap = -1
            for r in range(k + 1, n):
                if a[r][k] != 0:
                    swap = r
                    break
            if swap == -1:
                return 0
            a[k], a[swap] = a[swap], a[k]
            sign = -sign
        piv = a[k][k]
        ak = a[k]
        for i in range(k + 1, n):
            ai = a[i]
            aik = ai[k]
            for j in range(k + 1, n):
                ai[j] = (piv * ai[j] - aik * ak[j]) // prev_pivot
            ai[k] = 0
        prev_pivot = piv
    return sign * a[n - 1][n - 1]


def det_qr_householder(mat: Sequence[Sequence[float | int]]) -> float:
    """Householder QR factorization; det(A) = (-1)^flips * prod(diag(R))."""
    n = _validate_square(mat)
    r = [[float(v) for v in row] for row in mat]
    sign = 1.0
    for k in range(n):
        norm = math.sqrt(sum(r[i][k] * r[i][k] for i in range(k, n)))
        if norm == 0.0:
            return 0.0
        alpha = -norm if r[k][k] >= 0.0 else norm
        v = [r[i][k] for i in range(k, n)]
        v[0] -= alpha
        v_norm2 = sum(x * x for x in v)
        if v_norm2 == 0.0:
            continue
        sign = -sign
        beta = 2.0 / v_norm2
        for j in range(k, n):
            dot = sum(v[i - k] * r[i][j] for i in range(k, n))
            scale = beta * dot
            for i in range(k, n):
                r[i][j] -= scale * v[i - k]
    det = sign
    for i in range(n):
        det *= r[i][i]
    return det


def det_cholesky_spd(mat: Sequence[Sequence[float | int]]) -> float:
    """Cholesky L*L^T determinant for symmetric positive-definite matrices: det(A) = (prod L_ii)^2."""
    n = _validate_square(mat)
    l = [[0.0] * n for _ in range(n)]
    for i in range(n):
        li = l[i]
        for j in range(i + 1):
            s = sum(li[k] * l[j][k] for k in range(j))
            if i == j:
                val = float(mat[i][i]) - s
                if val <= 0.0:
                    raise ValueError("Matrix is not symmetric positive-definite")
                li[j] = math.sqrt(val)
            else:
                li[j] = (float(mat[i][j]) - s) / l[j][j]
    prod = 1.0
    for i in range(n):
        prod *= l[i][i]
    return prod * prod
