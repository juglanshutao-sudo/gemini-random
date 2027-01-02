import math


def electric_potential(charges: list[tuple[float, float, float]], x: float, y: float, eps: float = 0.05) -> float:
    if eps <= 0.0 or not math.isfinite(eps):
        raise ValueError("eps must be finite and > 0")
    v = 0.0
    for cx, cy, q in charges:
        r = math.hypot(x - cx, y - cy)
        v += q / math.sqrt(r * r + eps * eps)
    return v


def electric_field(charges: list[tuple[float, float, float]], x: float, y: float, eps: float = 0.05) -> tuple[float, float]:
    if eps <= 0.0 or not math.isfinite(eps):
        raise ValueError("eps must be finite and > 0")
    ex = 0.0
    ey = 0.0
    for cx, cy, q in charges:
        dx = x - cx
        dy = y - cy
        r2 = dx * dx + dy * dy + eps * eps
        inv_r3 = q / (r2 * math.sqrt(r2))
        ex += dx * inv_r3
        ey += dy * inv_r3
    return ex, ey


def trace_streamline(
    charges: list[tuple[float, float, float]],
    x0: float,
    y0: float,
    step: float = 0.05,
    max_steps: int = 120,
    direction: float = 1.0,
    eps: float = 0.05,
    bound: float = 10.0,
) -> list[tuple[float, float]]:
    if eps <= 0.0 or step <= 0.0 or max_steps < 0:
        raise ValueError("eps > 0, step > 0, and max_steps >= 0 required")
    pts = [(x0, y0)]
    x, y = x0, y0
    for _ in range(max_steps):
        ex, ey = electric_field(charges, x, y, eps=eps)
        mag = math.hypot(ex, ey)
        if mag < 1e-9:
            break
        dx1 = direction * step * ex / mag
        dy1 = direction * step * ey / mag
        ex2, ey2 = electric_field(charges, x + 0.5 * dx1, y + 0.5 * dy1, eps=eps)
        mag2 = math.hypot(ex2, ey2)
        if mag2 < 1e-9:
            break
        x += direction * step * ex2 / mag2
        y += direction * step * ey2 / mag2
        if abs(x) > bound or abs(y) > bound:
            break
        pts.append((x, y))
        if any(math.hypot(x - cx, y - cy) < max(eps, 0.08) for cx, cy, _ in charges):
            break
    return pts
