"""Matrix determinant algorithms: Bareiss exact integer, LU partial pivot, QR Householder, Unpivoted Gaussian."""

from __future__ import annotations
import math
from typing import Sequence


def _validate_square(mat: Sequence[Sequence[int | float]]) -> int:
    if not isinstance(mat, (list, tuple)) or len(mat) == 0:
        raise ValueError("Matrix must be a non-empty square sequence.")
    n = len(mat)
    for row in mat:
        if not isinstance(row, (list, tuple)) or len(row) != n:
            raise ValueError("Matrix must be square (all rows length N).")
        for x in row:
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                raise TypeError("Matrix entries must be int or float (not bool).")
            if isinstance(x, float) and not math.isfinite(x):
                raise ValueError("Matrix entries must be finite.")
    return n


def det_bareiss_exact(mat: Sequence[Sequence[int]]) -> int:
    """Exact fraction-free Bareiss algorithm for integer matrices in O(N^3)."""
    n = _validate_square(mat)
    for row in mat:
        for x in row:
            if not isinstance(x, int) or isinstance(x, bool):
                raise TypeError("Bareiss exact determinant requires integer entries.")
    a = [list(row) for row in mat]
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
        pivot = a[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                a[i][j] = (a[i][j] * pivot - a[i][k] * a[k][j]) // prev_pivot
            a[i][k] = 0
        prev_pivot = pivot
    return sign * a[n - 1][n - 1]


def det_lu_partial_pivot(mat: Sequence[Sequence[int | float]]) -> float:
    """LU decomposition with partial pivoting in O(N^3)."""
    n = _validate_square(mat)
    a = [[float(x) for x in row] for row in mat]
    sign = 1.0
    for k in range(n):
        piv_row = k
        piv_val = abs(a[k][k])
        for r in range(k + 1, n):
            v = abs(a[r][k])
            if v > piv_val:
                piv_val = v
                piv_row = r
        if piv_val == 0.0:
            return 0.0
        if piv_row != k:
            a[k], a[piv_row] = a[piv_row], a[k]
            sign = -sign
        akk = a[k][k]
        row_k = a[k]
        for i in range(k + 1, n):
            row_i = a[i]
            factor = row_i[k] / akk
            if factor != 0.0:
                for j in range(k + 1, n):
                    row_i[j] -= factor * row_k[j]
    prod = sign
    for i in range(n):
        prod *= a[i][i]
    return prod


def det_gaussian_no_pivot(mat: Sequence[Sequence[int | float]]) -> float:
    """Unpivoted Gaussian elimination (swaps only on exact zero pivot) to expose numerical instability."""
    n = _validate_square(mat)
    a = [[float(x) for x in row] for row in mat]
    sign = 1.0
    for k in range(n):
        if a[k][k] == 0.0:
            swap = -1
            for r in range(k + 1, n):
                if a[r][k] != 0.0:
                    swap = r
                    break
            if swap == -1:
                return 0.0
            a[k], a[swap] = a[swap], a[k]
            sign = -sign
        akk = a[k][k]
        row_k = a[k]
        for i in range(k + 1, n):
            row_i = a[i]
            factor = row_i[k] / akk
            if factor != 0.0:
                for j in range(k + 1, n):
                    row_i[j] -= factor * row_k[j]
    prod = sign
    for i in range(n):
        prod *= a[i][i]
    return prod


def det_qr_householder(mat: Sequence[Sequence[int | float]]) -> float:
    """Householder QR determinant: det(A) = (-1)^reflections * prod(diag(R))."""
    n = _validate_square(mat)
    r_mat = [[float(x) for x in row] for row in mat]
    sign = 1.0
    for k in range(n - 1):
        norm_sq = 0.0
        for i in range(k, n):
            norm_sq += r_mat[i][k] * r_mat[i][k]
        norm = math.sqrt(norm_sq)
        if norm == 0.0:
            continue
        x0 = r_mat[k][k]
        alpha = -norm if x0 >= 0.0 else norm
        v0 = x0 - alpha
        v = [0.0] * (n - k)
        v[0] = v0
        v_norm_sq = v0 * v0
        for i in range(k + 1, n):
            vi = r_mat[i][k]
            v[i - k] = vi
            v_norm_sq += vi * vi
        if v_norm_sq == 0.0:
            continue
        beta = 2.0 / v_norm_sq
        sign = -sign
        r_mat[k][k] = alpha
        for i in range(k + 1, n):
            r_mat[i][k] = 0.0
        for j in range(k + 1, n):
            dot = 0.0
            for i in range(k, n):
                dot += v[i - k] * r_mat[i][j]
            scale = beta * dot
            for i in range(k, n):
                r_mat[i][j] -= scale * v[i - k]
    prod = sign
    for i in range(n):
        prod *= r_mat[i][i]
    return prod
