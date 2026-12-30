"""2D Electrostatics kernel: Coulomb E-field, potential, RK4 field lines, and discrete Gauss flux."""

from dataclasses import dataclass
import math
from typing import List, Tuple


@dataclass
class Charge:
    x: float
    y: float
    q: float


def electric_field(charges: List[Charge], x: float, y: float, eps: float = 1e-4) -> Tuple[float, float]:
    """2D Coulomb/line-charge electric field E = sum q * r_vec / (|r|^2 + eps)."""
    ex = ey = 0.0
    for c in charges:
        dx = x - c.x
        dy = y - c.y
        r2 = dx * dx + dy * dy + eps
        ex += c.q * dx / r2
        ey += c.q * dy / r2
    return ex, ey


def electric_potential(charges: List[Charge], x: float, y: float, eps: float = 1e-4) -> float:
    """2D logarithmic potential V = -sum (q / 2) * ln(r^2 + eps), matching E = -grad V."""
    v = 0.0
    for c in charges:
        dx = x - c.x
        dy = y - c.y
        v -= 0.5 * c.q * math.log(dx * dx + dy * dy + eps)
    return v


def trace_field_line_rk4(
    charges: List[Charge],
    x0: float,
    y0: float,
    direction: float = 1.0,
    step: float = 0.05,
    max_steps: int = 300,
    bounds: float = 6.0,
    stop_radius: float = 0.12,
) -> List[Tuple[float, float]]:
    """Trace normalized electric field line using 4th-order Runge-Kutta."""
    def unit_e(px: float, py: float) -> Tuple[float, float]:
        ex, ey = electric_field(charges, px, py)
        mag = math.hypot(ex, ey)
        if mag < 1e-12:
            return 0.0, 0.0
        return direction * ex / mag, direction * ey / mag

    pts = [(x0, y0)]
    x, y = x0, y0
    for _ in range(max_steps):
        k1x, k1y = unit_e(x, y)
        if k1x == 0.0 and k1y == 0.0:
            break
        k2x, k2y = unit_e(x + 0.5 * step * k1x, y + 0.5 * step * k1y)
        k3x, k3y = unit_e(x + 0.5 * step * k2x, y + 0.5 * step * k2y)
        k4x, k4y = unit_e(x + step * k3x, y + step * k3y)
        x += (step / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
        y += (step / 6.0) * (k1y + 2.0 * k2y + 2.0 * k3y + k4y)
        pts.append((x, y))
        if abs(x) > bounds or abs(y) > bounds:
            break
        if any(math.hypot(x - c.x, y - c.y) < stop_radius for c in charges):
            break
    return pts


def gauss_circle_flux(charges: List[Charge], cx: float, cy: float, radius: float, n_samples: int = 720) -> Tuple[float, float]:
    """Numerically integrate 2D Gauss flux oint E . n ds around circle; theoretical = 2*pi*q_enclosed."""
    flux = 0.0
    dtheta = 2.0 * math.pi / n_samples
    ds = radius * dtheta
    for i in range(n_samples):
        th = (i + 0.5) * dtheta
        nx, ny = math.cos(th), math.sin(th)
        px, py = cx + radius * nx, cy + radius * ny
        ex, ey = electric_field(charges, px, py, eps=1e-9)
        flux += (ex * nx + ey * ny) * ds
    q_enc = sum(c.q for c in charges if math.hypot(c.x - cx, c.y - cy) < radius)
    return flux, 2.0 * math.pi * q_enc
