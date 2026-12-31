import math
import numpy as np


def potential_and_field(x: float, y: float, charges: list[tuple[float, float, float]], eps: float = 1e-4) -> tuple[float, float, float]:
    """Compute electrostatic potential V and field (Ex, Ey) for point charges (cx, cy, q)."""
    if not charges:
        return 0.0, 0.0, 0.0
    v = 0.0
    ex = 0.0
    ey = 0.0
    for cx, cy, q in charges:
        dx = x - cx
        dy = y - cy
        r2 = dx * dx + dy * dy + eps
        r = math.sqrt(r2)
        v += q / r
        inv_r3 = q / (r2 * r)
        ex += dx * inv_r3
        ey += dy * inv_r3
    return v, ex, ey


def trace_streamline(x0: float, y0: float, charges: list[tuple[float, float, float]], step: float = 0.05, max_steps: int = 200, direction: int = 1) -> list[tuple[float, float]]:
    """RK2 midpoint streamline integration along unit E-field."""
    pts = [(float(x0), float(y0))]
    x, y = float(x0), float(y0)
    sgn = 1.0 if direction >= 0 else -1.0
    for _ in range(max_steps):
        _, ex, ey = potential_and_field(x, y, charges)
        mag = math.hypot(ex, ey)
        if mag < 1e-8:
            break
        mx = x + 0.5 * step * sgn * (ex / mag)
        my = y + 0.5 * step * sgn * (ey / mag)
        _, ex2, ey2 = potential_and_field(mx, my, charges)
        mag2 = math.hypot(ex2, ey2)
        if mag2 < 1e-8:
            break
        x += step * sgn * (ex2 / mag2)
        y += step * sgn * (ey2 / mag2)
        pts.append((x, y))
        if abs(x) > 5.0 or abs(y) > 5.0:
            break
        if any(math.hypot(x - cx, y - cy) < 0.08 for cx, cy, _ in charges):
            break
    return pts
