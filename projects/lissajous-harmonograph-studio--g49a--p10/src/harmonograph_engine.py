"""Analytical 2-pendulum damped Harmonograph & Lissajous trajectory engine."""
from __future__ import annotations
import math
from typing import List, Tuple


def sample_harmonograph(
    fx: float, fy: float, phase: float = math.pi / 2.0,
    dx: float = 0.015, dy: float = 0.015,
    t_max: float = 40.0, steps: int = 1200
) -> List[Tuple[float, float]]:
    if steps < 2 or t_max <= 0 or dx < 0 or dy < 0:
        raise ValueError("Invalid harmonograph parameters")
    if not all(math.isfinite(v) for v in (fx, fy, phase, dx, dy, t_max)):
        raise ValueError("Parameters must be finite")
    pts = []
    dt = t_max / (steps - 1)
    for i in range(steps):
        t = i * dt
        x = math.sin(fx * t + phase) * math.exp(-dx * t)
        y = math.sin(fy * t) * math.exp(-dy * t)
        pts.append((x, y))
    return pts


def closed_period_ratio(fx: int, fy: int) -> Tuple[int, int]:
    if fx <= 0 or fy <= 0:
        raise ValueError("Frequencies must be positive integers")
    g = math.gcd(fx, fy)
    return fx // g, fy // g
