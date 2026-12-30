"""2D Electrostatics Sandbox V2: RK4 field-line tracing with null/saddle oscillation stop & Gauss's Law flux."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import math


@dataclass
class Charge:
    x: float
    y: float
    q: float


def electric_field(charges: List[Charge], x: float, y: float, softening: float = 1e-4) -> Tuple[float, float]:
    ex, ey = 0.0, 0.0
    for c in charges:
        dx = x - c.x
        dy = y - c.y
        r2 = dx * dx + dy * dy + softening * softening
        ex += c.q * dx / r2
        ey += c.q * dy / r2
    return ex, ey


def electric_potential(charges: List[Charge], x: float, y: float, softening: float = 1e-4) -> float:
    v = 0.0
    for c in charges:
        r = math.hypot(x - c.x, y - c.y)
        v += -c.q * math.log(max(r, softening))
    return v


def trace_field_line_rk4(
    charges: List[Charge], x0: float, y0: float, direction: float = 1.0,
    step: float = 0.05, max_steps: int = 300, stop_radius: float = 0.12,
    bounds: Tuple[float, float, float, float] = (-5.0, 5.0, -5.0, 5.0),
) -> List[Tuple[float, float]]:
    pts = [(x0, y0)]
    x, y = x0, y0
    xmin, xmax, ymin, ymax = bounds
    prev_ux, prev_uy = None, None

    def unit_field(px: float, py: float):
        ex, ey = electric_field(charges, px, py)
        mag = math.hypot(ex, ey)
        if mag < 1e-12:
            return 0.0, 0.0, 0.0
        return direction * ex / mag, direction * ey / mag, mag

    for _ in range(max_steps):
        if any(math.hypot(x - c.x, y - c.y) < stop_radius for c in charges) and len(pts) > 3:
            break
        k1x, k1y, m1 = unit_field(x, y)
        if m1 < 1e-12:
            break
        # Terminate at null/saddle points if direction flips (dot product < -0.5)
        if prev_ux is not None and (k1x * prev_ux + k1y * prev_uy) < -0.5:
            break
        k2x, k2y, _ = unit_field(x + 0.5 * step * k1x, y + 0.5 * step * k1y)
        k3x, k3y, _ = unit_field(x + 0.5 * step * k2x, y + 0.5 * step * k2y)
        k4x, k4y, _ = unit_field(x + step * k3x, y + step * k3y)
        nx = x + (step / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        ny = y + (step / 6.0) * (k1y + 2 * k2y + 2 * k3y + k4y)
        if math.hypot(nx - x, ny - y) < 0.25 * step or not (xmin <= nx <= xmax and ymin <= ny <= ymax):
            break
        prev_ux, prev_uy = k1x, k1y
        x, y = nx, ny
        pts.append((x, y))
    return pts


def gauss_circle_flux(charges: List[Charge], cx: float, cy: float, radius: float, n_samples: int = 720) -> Tuple[float, float]:
    """Numerical 2D Gauss flux integral vs theoretical 2*pi*Q_enc (0.5 weight for exact boundary charges)."""
    flux = 0.0
    dtheta = 2.0 * math.pi / n_samples
    for i in range(n_samples):
        th = i * dtheta
        nx, ny = math.cos(th), math.sin(th)
        px, py = cx + radius * nx, cy + radius * ny
        ex, ey = electric_field(charges, px, py)
        flux += (ex * nx + ey * ny) * radius * dtheta
    q_enc = 0.0
    for c in charges:
        r = math.hypot(c.x - cx, c.y - cy)
        if abs(r - radius) < 1e-9:
            q_enc += 0.5 * c.q
        elif r < radius:
            q_enc += c.q
    return flux, 2.0 * math.pi * q_enc
