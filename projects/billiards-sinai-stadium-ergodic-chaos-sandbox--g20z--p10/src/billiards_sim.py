"""Bunimovich Stadium & Circle Billiards exact ray-reflection simulator and divergence estimator."""
from __future__ import annotations

import math


def _ray_circle_hit(x: float, y: float, vx: float, vy: float, cx: float, cy: float, r: float, inside: bool) -> float | None:
    dx, dy = x - cx, y - cy
    b = 2.0 * (dx * vx + dy * vy)
    c = dx * dx + dy * dy - r * r
    disc = b * b - 4.0 * c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = (-b - sq) * 0.5
    t2 = (-b + sq) * 0.5
    eps = 1e-9
    if inside:
        return t2 if t2 > eps else None
    if t1 > eps:
        return t1
    return t2 if t2 > eps else None


def simulate_stadium(x0: float, y0: float, theta0: float, half_len: float = 1.0, radius: float = 1.0, bounces: int = 80) -> list[tuple[float, float, float, float]]:
    """Simulate unit-speed billiard inside Bunimovich stadium (half_len=0 reduces to integrable circle)."""
    x, y = float(x0), float(y0)
    vx, vy = math.cos(theta0), math.sin(theta0)
    pts = [(x, y, vx, vy)]
    eps = 1e-9
    for _ in range(bounces):
        best_t = float("inf")
        best_nx, best_ny = 0.0, 0.0
        # Top & bottom horizontal walls y = +/- radius, |x| <= half_len
        if half_len > 0.0 and abs(vy) > eps:
            for yw, ny in ((radius, -1.0), (-radius, 1.0)):
                t = (yw - y) / vy
                if t > eps:
                    xh = x + t * vx
                    if -half_len - 1e-9 <= xh <= half_len + 1e-9 and t < best_t:
                        best_t, best_nx, best_ny = t, 0.0, ny
        # Right semicircle centered at (+half_len, 0) with x >= half_len
        t_r = _ray_circle_hit(x, y, vx, vy, half_len, 0.0, radius, inside=True)
        if t_r is not None and t_r < best_t:
            xh, yh = x + t_r * vx, y + t_r * vy
            if xh >= half_len - 1e-7:
                best_t = t_r
                best_nx, best_ny = -(xh - half_len) / radius, -yh / radius
        # Left semicircle centered at (-half_len, 0) with x <= -half_len
        t_l = _ray_circle_hit(x, y, vx, vy, -half_len, 0.0, radius, inside=True)
        if t_l is not None and t_l < best_t:
            xh, yh = x + t_l * vx, y + t_l * vy
            if xh <= -half_len + 1e-7:
                best_t = t_l
                best_nx, best_ny = -(xh + half_len) / radius, -yh / radius
        if not math.isfinite(best_t):
            break
        x += best_t * vx
        y += best_t * vy
        dot = vx * best_nx + vy * best_ny
        vx -= 2.0 * dot * best_nx
        vy -= 2.0 * dot * best_ny
        norm = math.hypot(vx, vy)
        vx /= norm
        vy /= norm
        pts.append((x, y, vx, vy))
    return pts


def trajectory_divergence(half_len: float, delta: float = 1e-6, bounces: int = 35) -> float:
    a = simulate_stadium(0.1, 0.2, 0.73, half_len=half_len, bounces=bounces)
    b = simulate_stadium(0.1, 0.2, 0.73 + delta, half_len=half_len, bounces=bounces)
    n = min(len(a), len(b)) - 1
    return math.hypot(a[n][0] - b[n][0], a[n][1] - b[n][1])
