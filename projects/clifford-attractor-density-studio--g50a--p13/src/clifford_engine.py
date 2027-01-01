"""Clifford Strange Attractor log-density renderer and Lyapunov exponent telemetry engine."""

import math

PRESETS = {
    "silk": (-1.4, 1.6, 1.0, 0.7),
    "ribbon": (-1.7, 1.8, -0.9, -0.4),
    "vortex": (1.7, 1.7, 0.6, 1.2),
    "coral": (-1.8, -2.0, -0.5, -0.9),
}


def _check_finite(val, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        raise ValueError(f"{name} must be finite number")
    return float(val)


def iterate_clifford(a: float, b: float, c: float, d: float, steps: int = 50000, burn_in: int = 100) -> dict:
    a, b, c, d = (_check_finite(v, k) for k, v in (("a", a), ("b", b), ("c", c), ("d", d)))
    if isinstance(steps, bool) or not isinstance(steps, int) or steps <= 0:
        raise ValueError("steps must be positive int")
    if isinstance(burn_in, bool) or not isinstance(burn_in, int) or burn_in < 0:
        raise ValueError("burn_in must be non-negative int")
    x, y = 0.1, 0.1
    for _ in range(burn_in):
        x, y = math.sin(a * y) + c * math.cos(a * x), math.sin(b * x) + d * math.cos(b * y)
    min_x = max_x = x
    min_y = max_y = y
    lyap_sum = 0.0
    vx, vy = 1.0, 0.0
    pts = []
    for _ in range(steps):
        # Jacobian of Clifford map
        j00 = -a * c * math.sin(a * x)
        j01 = a * math.cos(a * y)
        j10 = b * math.cos(b * x)
        j11 = -b * d * math.sin(b * y)
        nvx = j00 * vx + j01 * vy
        nvy = j10 * vx + j11 * vy
        norm = math.hypot(nvx, nvy)
        if norm > 1e-15:
            lyap_sum += math.log(norm)
            vx, vy = nvx / norm, nvy / norm
        else:
            lyap_sum += math.log(1e-15)
        x, y = math.sin(a * y) + c * math.cos(a * x), math.sin(b * x) + d * math.cos(b * y)
        if x < min_x: min_x = x
        if x > max_x: max_x = x
        if y < min_y: min_y = y
        if y > max_y: max_y = y
        pts.append((x, y))
    return {
        "bbox": (min_x, max_x, min_y, max_y),
        "lyapunov": lyap_sum / steps,
        "count": len(pts),
        "points": pts,
    }


def render_density_grid(a: float, b: float, c: float, d: float, grid_size: int = 64, steps: int = 20000) -> list[list[float]]:
    if isinstance(grid_size, bool) or not isinstance(grid_size, int) or grid_size < 4:
        raise ValueError("grid_size must be int >= 4")
    res = iterate_clifford(a, b, c, d, steps=steps)
    min_x, max_x, min_y, max_y = res["bbox"]
    sx = max(max_x - min_x, 1e-9)
    sy = max(max_y - min_y, 1e-9)
    hist = [[0] * grid_size for _ in range(grid_size)]
    for x, y in res["points"]:
        gx = min(grid_size - 1, max(0, int((x - min_x) / sx * (grid_size - 1))))
        gy = min(grid_size - 1, max(0, int((y - min_y) / sy * (grid_size - 1))))
        hist[gy][gx] += 1
    mx = max(max(row) for row in hist)
    denom = math.log1p(mx) if mx > 0 else 1.0
    return [[math.log1p(v) / denom for v in row] for row in hist]
