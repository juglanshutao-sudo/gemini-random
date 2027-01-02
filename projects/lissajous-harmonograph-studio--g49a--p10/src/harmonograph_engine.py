"""Analytical 2-pendulum damped Harmonograph & Lissajous trajectory engine (V2)."""
from __future__ import annotations
import math
from typing import List, Tuple


def sample_harmonograph(
    fx: float, fy: float, phase: float = math.pi / 2.0,
    dx: float = 0.015, dy: float = 0.015,
    t_max: float = 40.0, steps: int = 1200
) -> List[Tuple[float, float]]:
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 2:
        raise ValueError("steps must be an int >= 2")
    for v in (fx, fy, phase, dx, dy, t_max):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            raise ValueError("Parameters must be finite numbers")
    if t_max <= 0 or dx < 0 or dy < 0:
        raise ValueError("Invalid harmonograph parameters")
    pts = []
    dt = t_max / (steps - 1)
    for i in range(steps):
        t = i * dt
        x = math.sin(fx * t + phase) * math.exp(-dx * t)
        y = math.sin(fy * t) * math.exp(-dy * t)
        pts.append((x, y))
    return pts


def closed_period_ratio(fx: int, fy: int) -> Tuple[int, int]:
    if not (isinstance(fx, int) and isinstance(fy, int)) or isinstance(fx, bool) or isinstance(fy, bool):
        raise ValueError("Frequencies must be positive integers")
    if fx <= 0 or fy <= 0:
        raise ValueError("Frequencies must be positive integers")
    g = math.gcd(fx, fy)
    return fx // g, fy // g
