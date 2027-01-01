"""Pure-Python SPD linear solvers: Steepest Descent, Unpreconditioned CG, Jacobi-PCG, Symmetric SSOR-PCG."""
import math
from typing import Sequence


def _is_real_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _validate_spd_inputs(A: Sequence[Sequence[float]], b: Sequence[float]) -> int:
    n = len(A)
    if n == 0:
        raise ValueError("Matrix A must be non-empty")
    if len(b) != n:
        raise ValueError("Vector b length must match A dimension")
    for i, row in enumerate(A):
        if len(row) != n:
            raise ValueError("Matrix A must be square")
        if not _is_real_num(b[i]):
            raise ValueError("Vector b must contain finite real numbers")
        for v in row:
            if not _is_real_num(v):
                raise ValueError("Matrix A must contain finite real numbers")
        if row[i] <= 0.0:
            raise ValueError(f"SPD matrix requires strictly positive diagonal (A[{i}][{i}]={row[i]})")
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
    r = [float(v) for v in b]
    nb = norm2(r) or 1.0
    for it in range(1, max_iter + 1):
        rr = dot(r, r)
        if math.sqrt(rr) / nb <= tol:
            return x, it - 1
        Ar = matvec(A, r)
        rAr = dot(r, Ar)
        if rAr <= 1e-30:
            raise ValueError("Non-positive curvature encountered (matrix not SPD)")
        alpha = rr / rAr
        for i in range(n):
            x[i] += alpha * r[i]
            r[i] -= alpha * Ar[i]
    return x, max_iter


def solve_cg(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    x = [0.0] * n
    r = [float(v) for v in b]
    p = list(r)
    rr = dot(r, r)
    nb = norm2(r) or 1.0
    for it in range(1, max_iter + 1):
        if math.sqrt(rr) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            raise ValueError("Non-positive curvature encountered (matrix not SPD)")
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
    inv_diag = [1.0 / A[i][i] for i in range(n)]
    x = [0.0] * n
    r = [float(v) for v in b]
    z = [inv_diag[i] * r[i] for i in range(n)]
    p = list(z)
    rz = dot(r, z)
    nb = norm2(r) or 1.0
    for it in range(1, max_iter + 1):
        if norm2(r) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            raise ValueError("Non-positive curvature encountered (matrix not SPD)")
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
    """Apply symmetric SSOR preconditioner M^{-1} = omega*(2-omega) * (D+wU)^{-1} D (D+wL)^{-1}."""
    if not _is_real_num(omega) or not (0.0 < omega < 2.0):
        raise ValueError("SSOR relaxation omega must satisfy 0 < omega < 2")
    n = len(r)
    y = [0.0] * n
    for i in range(n):
        row = A[i]
        if row[i] <= 0.0:
            raise ValueError(f"Non-positive diagonal A[{i}][{i}]={row[i]}")
        s = r[i]
        for j in range(i):
            s -= omega * row[j] * y[j]
        y[i] = s / row[i]
    z = [0.0] * n
    scale = omega * (2.0 - omega)
    for i in range(n - 1, -1, -1):
        row = A[i]
        s = scale * row[i] * y[i]
        for j in range(i + 1, n):
            s -= omega * row[j] * z[j]
        z[i] = s / row[i]
    return z


def solve_pcg_ssor(A: list[list[float]], b: list[float], tol: float = 1e-8, max_iter: int = 800, omega: float = 1.2) -> tuple[list[float], int]:
    n = _validate_spd_inputs(A, b)
    if not _is_real_num(omega) or not (0.0 < omega < 2.0):
        raise ValueError("SSOR relaxation omega must satisfy 0 < omega < 2")
    x = [0.0] * n
    r = [float(v) for v in b]
    z = _apply_ssor(A, r, omega)
    p = list(z)
    rz = dot(r, z)
    nb = norm2(r) or 1.0
    for it in range(1, max_iter + 1):
        if norm2(r) / nb <= tol:
            return x, it - 1
        Ap = matvec(A, p)
        pAp = dot(p, Ap)
        if pAp <= 1e-30:
            raise ValueError("Non-positive curvature encountered (matrix not SPD)")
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
