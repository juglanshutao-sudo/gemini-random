"""Pure-Python SPD linear solvers: Steepest Descent, Unpreconditioned CG, Jacobi-PCG, SSOR-PCG."""
import math
from typing import Sequence


def _validate_spd_inputs(A: Sequence[Sequence[float]], b: Sequence[float]) -> int:
    n = len(A)
    if n == 0:
        raise ValueError("Matrix A must be non-empty")
    if len(b) != n:
        raise ValueError("Vector b length must match A dimension")
    for row in A:
        if len(row) != n:
            raise ValueError("Matrix A must be square")
    return n


def matvec(A: list[list[float]], x: list[float]) -> list[float]:
    return [sum(a * xv for a, xv in zip(row, x)) for row in A]


def dot(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def norm2(v: list[float]) -> float:
    return math.sqrt(sum(a * a for a in v))


def rel_residual(A: list[list[float]], x: list[float], b: list[float]) -> float:
    nb = norm2(b)
    if nb == 0.0:
        return norm2(matvec(A, x))
    Ax = matvec(A, x)
    return math.sqrt(sum((bi - axi) ** 2 for bi, axi in zip(b, Ax))) / nb


def solve_steepest_descent(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    x = [0.0] * n
    r = list(b)
    nb = norm2(b) or 1.0
    for it in range(1, max_iter + 1):
        rr = dot(r, r)
        if math.sqrt(rr) / nb <= tol:
            return x, it - 1
        Ar = matvec(A, r)
        rAr = dot(r, Ar)
        if rAr <= 1e-30:
            return x, it
        alpha = rr / rAr
        for i in range(n):
            x[i] += alpha * r[i]
            r[i] -= alpha * Ar[i]
    return x, max_iter


def solve_cg(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    x = [0.0] * n
    r = list(b)
    p = list(r)
    rr = dot(r, r)
    nb = norm2(b) or 1.0
    for it in range(1, max_iter + 1):
        if math.sqrt(rr) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            return x, it
        alpha = rr / pAp
        for i in range(n):
            x[i] += alpha * p[i]
            r[i] -= alpha * Ap[i]
        rr_new = dot(r, r)
        beta = rr_new / rr
        for i in range(n):
            p[i] = r[i] + beta * p[i]
        rr = rr_new
    return x, max_iter


def solve_pcg_jacobi(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    inv_diag = [1.0 / A[i][i] if abs(A[i][i]) > 1e-30 else 1.0 for i in range(n)]
    x = [0.0] * n
    r = list(b)
    z = [inv_diag[i] * r[i] for i in range(n)]
    p = list(z)
    rz = dot(r, z)
    nb = norm2(b) or 1.0
    for it in range(1, max_iter + 1):
        if norm2(r) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            return x, it
        alpha = rz / pAp
        for i in range(n):
            x[i] += alpha * p[i]
            r[i] -= alpha * Ap[i]
            z[i] = inv_diag[i] * r[i]
        rz_new = dot(r, z)
        beta = rz_new / rz if abs(rz) > 1e-30 else 0.0
        for i in range(n):
            p[i] = z[i] + beta * p[i]
        rz = rz_new
    return x, max_iter


def _apply_ssor(A: list[list[float]], r: list[float], omega: float = 1.2) -> list[float]:
    n = len(r)
    y = [0.0] * n
    for i in range(n):
        s = r[i]
        row = A[i]
        for j in range(i):
            s -= omega * row[j] * y[j]
        y[i] = s / row[i]
    z = [0.0] * n
    scale = omega * (2.0 - omega)
    for i in range(n - 1, -1, -1):
        s = A[i][i] * y[i]
        row = A[i]
        for j in range(i + 1, n):
            s -= omega * row[j] * z[j]
        z[i] = (scale * s) / row[i]
    return z


def solve_pcg_ssor(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800, omega: float = 1.2) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    x = [0.0] * n
    r = list(b)
    z = _apply_ssor(A, r, omega)
    p = list(z)
    rz = dot(r, z)
    nb = norm2(b) or 1.0
    for it in range(1, max_iter + 1):
        if norm2(r) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            return x, it
        alpha = rz / pAp
        for i in range(n):
            x[i] += alpha * p[i]
            r[i] -= alpha * Ap[i]
        z = _apply_ssor(A, r, omega)
        rz_new = dot(r, z)
        beta = rz_new / rz if abs(rz) > 1e-30 else 0.0
        for i in range(n):
            p[i] = z[i] + beta * p[i]
        rz = rz_new
    return x, max_iter
