"""Core implementations of 5 differentiation methods:
1. Forward Finite Difference (FD-Forward)
2. Central Finite Difference (FD-Central)
3. Complex-Step Differentiation (Squire & Trapp, 1998)
4. Forward-Mode Dual-Number Automatic Differentiation
5. Chebyshev Spectral Differentiation Matrix (Trefethen, 2000)
"""
from __future__ import annotations
import cmath
import math
from dataclasses import dataclass
from typing import Callable, Tuple
import numpy as np


@dataclass(frozen=True)
class Dual:
    val: float
    der: float = 0.0

    def __add__(self, other: "Dual | float") -> "Dual":
        if isinstance(other, Dual):
            return Dual(self.val + other.val, self.der + other.der)
        return Dual(self.val + float(other), self.der)

    __radd__ = __add__

    def __sub__(self, other: "Dual | float") -> "Dual":
        if isinstance(other, Dual):
            return Dual(self.val - other.val, self.der - other.der)
        return Dual(self.val - float(other), self.der)

    def __rsub__(self, other: "Dual | float") -> "Dual":
        return Dual(float(other) - self.val, -self.der)

    def __neg__(self) -> "Dual":
        return Dual(-self.val, -self.der)

    def __mul__(self, other: "Dual | float") -> "Dual":
        if isinstance(other, Dual):
            return Dual(self.val * other.val, self.val * other.der + self.der * other.val)
        c = float(other)
        return Dual(self.val * c, self.der * c)

    __rmul__ = __mul__

    def __truediv__(self, other: "Dual | float") -> "Dual":
        if isinstance(other, Dual):
            return Dual(
                self.val / other.val,
                (self.der * other.val - self.val * other.der) / (other.val * other.val),
            )
        c = float(other)
        return Dual(self.val / c, self.der / c)

    def __rtruediv__(self, other: "Dual | float") -> "Dual":
        c = float(other)
        return Dual(c / self.val, -c * self.der / (self.val * self.val))

    def __pow__(self, p: float) -> "Dual":
        return Dual(self.val ** p, p * (self.val ** (p - 1.0)) * self.der)


def d_exp(u: Dual) -> Dual:
    ev = math.exp(u.val)
    return Dual(ev, ev * u.der)


def d_sin(u: Dual) -> Dual:
    return Dual(math.sin(u.val), math.cos(u.val) * u.der)


def d_cos(u: Dual) -> Dual:
    return Dual(math.cos(u.val), -math.sin(u.val) * u.der)


def d_sqrt(u: Dual) -> Dual:
    sv = math.sqrt(u.val)
    return Dual(sv, u.der / (2.0 * sv))


def d_log(u: Dual) -> Dual:
    return Dual(math.log(u.val), u.der / u.val)


# --- Three analytic benchmark functions with exact closed-form derivatives ---

def f1_real(x: float) -> float:
    """Squire & Trapp (1998) classic test function: exp(x) / sqrt(sin(x)^3 + cos(x)^3)."""
    return math.exp(x) / math.sqrt(math.sin(x) ** 3 + math.cos(x) ** 3)


def f1_complex(z: complex) -> complex:
    return cmath.exp(z) / cmath.sqrt(cmath.sin(z) ** 3 + cmath.cos(z) ** 3)


def f1_dual(u: Dual) -> Dual:
    return d_exp(u) / d_sqrt((d_sin(u) ** 3) + (d_cos(u) ** 3))


def f1_exact_deriv(x: float) -> float:
    s, c = math.sin(x), math.cos(x)
    g = s ** 3 + c ** 3
    gp = 3.0 * s * s * c - 3.0 * c * c * s
    return math.exp(x) * (g - 0.5 * gp) / (g ** 1.5)


def f2_real(x: float) -> float:
    """Oscillatory Gaussian packet: exp(-x^2) * sin(5x)."""
    return math.exp(-(x * x)) * math.sin(5.0 * x)


def f2_complex(z: complex) -> complex:
    return cmath.exp(-(z * z)) * cmath.sin(5.0 * z)


def f2_dual(u: Dual) -> Dual:
    return d_exp(-(u * u)) * d_sin(u * 5.0)


def f2_exact_deriv(x: float) -> float:
    return math.exp(-(x * x)) * (5.0 * math.cos(5.0 * x) - 2.0 * x * math.sin(5.0 * x))


def f3_real(x: float) -> float:
    """Log-cosine composition: log(1 + x^2) * cos(3x)."""
    return math.log(1.0 + x * x) * math.cos(3.0 * x)


def f3_complex(z: complex) -> complex:
    return cmath.log(1.0 + z * z) * cmath.cos(3.0 * z)


def f3_dual(u: Dual) -> Dual:
    return d_log(1.0 + u * u) * d_cos(u * 3.0)


def f3_exact_deriv(x: float) -> float:
    return (2.0 * x / (1.0 + x * x)) * math.cos(3.0 * x) - 3.0 * math.log(1.0 + x * x) * math.sin(3.0 * x)


TEST_FUNCTIONS = {
    "squire_trapp": {
        "label": "exp(x)/sqrt(sin³x+cos³x)",
        "x0": 0.5,
        "domain": (0.0, 1.0),
        "real": f1_real,
        "complex": f1_complex,
        "dual": f1_dual,
        "exact": f1_exact_deriv,
    },
    "gaussian_osc": {
        "label": "exp(-x²)·sin(5x)",
        "x0": 0.4,
        "domain": (-1.0, 1.0),
        "real": f2_real,
        "complex": f2_complex,
        "dual": f2_dual,
        "exact": f2_exact_deriv,
    },
    "log_cosine": {
        "label": "log(1+x²)·cos(3x)",
        "x0": 0.7,
        "domain": (-1.0, 1.0),
        "real": f3_real,
        "complex": f3_complex,
        "dual": f3_dual,
        "exact": f3_exact_deriv,
    },
}


def fd_forward(f: Callable[[float], float], x: float, h: float) -> float:
    return (f(x + h) - f(x)) / h


def fd_central(f: Callable[[float], float], x: float, h: float) -> float:
    return (f(x + h) - f(x - h)) / (2.0 * h)


def complex_step(f_c: Callable[[complex], complex], x: float, h: float) -> float:
    return f_c(complex(x, h)).imag / h


def dual_ad(f_d: Callable[[Dual], Dual], x: float) -> float:
    return f_d(Dual(x, 1.0)).der


def chebyshev_diff_matrix(n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Build Chebyshev-Gauss-Lobatto nodes x_j = cos(pi*j/N) on [-1, 1] and D_N matrix."""
    if n < 1:
        raise ValueError("n must be >= 1")
    j = np.arange(n + 1, dtype=np.float64)
    x = np.cos(np.pi * j / n)
    c = np.ones(n + 1, dtype=np.float64)
    c[0] = 2.0
    c[-1] = 2.0
    c = c * ((-1.0) ** j)
    X = np.tile(x, (n + 1, 1)).T
    dX = X - X.T
    D = np.outer(c, 1.0 / c) / (dX + np.eye(n + 1))
    D = D - np.diag(np.sum(D, axis=1))
    return x, D


def chebyshev_spectral_deriv_max_err(
    f: Callable[[float], float],
    f_exact: Callable[[float], float],
    n: int,
    domain: Tuple[float, float] = (-1.0, 1.0),
) -> float:
    """Compute max relative error of Chebyshev spectral differentiation on [a, b]."""
    a, b = domain
    xi, D = chebyshev_diff_matrix(n)
    x = 0.5 * (b - a) * xi + 0.5 * (a + b)
    vals = np.array([f(float(xv)) for xv in x], dtype=np.float64)
    deriv_num = (2.0 / (b - a)) * (D @ vals)
    deriv_true = np.array([f_exact(float(xv)) for xv in x], dtype=np.float64)
    global_norm = max(float(np.max(np.abs(deriv_true))), 1e-12)
    return float(np.max(np.abs(deriv_num - deriv_true)) / global_norm)
