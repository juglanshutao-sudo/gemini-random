"""4-Pendulum + Rotary Turntable Damped Harmonograph Curve & SVG Generator (V2)."""
import math
from typing import List, Tuple


def sample_harmonograph(
    f1=2.0, f2=3.0, f3=2.01, f4=3.0,
    p1=0.0, p2=math.pi / 2, p3=math.pi / 4, p4=0.0,
    d1=0.015, d2=0.015, d3=0.012, d4=0.012,
    a1=1.0, a2=0.8, a3=1.0, a4=0.8,
    rot_amp: float = 0.0, rot_freq: float = 0.5,
    duration=40.0, steps=4000
) -> List[Tuple[float, float]]:
    if steps <= 0 or duration <= 0:
        raise ValueError("steps and duration must be positive")
    pts: List[Tuple[float, float]] = []
    dt = duration / steps
    for i in range(steps + 1):
        t = i * dt
        x = a1 * math.exp(-d1 * t) * math.sin(f1 * t + p1) + a2 * math.exp(-d2 * t) * math.sin(f2 * t + p2)
        y = a3 * math.exp(-d3 * t) * math.sin(f3 * t + p3) + a4 * math.exp(-d4 * t) * math.sin(f4 * t + p4)
        if rot_amp != 0.0:
            x += rot_amp * math.exp(-0.5 * (d1 + d3) * t) * math.cos(rot_freq * t)
            y += rot_amp * math.exp(-0.5 * (d1 + d3) * t) * math.sin(rot_freq * t)
        pts.append((x, y))
    return pts


def export_svg(pts: List[Tuple[float, float]], size: int = 800, stroke: str = "#1e293b") -> str:
    if not pts:
        raise ValueError("pts must be non-empty")
    max_r = max(max(abs(x), abs(y)) for x, y in pts) or 1.0
    scale = (size * 0.44) / max_r
    cx = cy = size / 2.0
    d_parts = [f"M {cx + pts[0][0]*scale:.2f} {cy + pts[0][1]*scale:.2f}"]
    for x, y in pts[1:]:
        d_parts.append(f"L {cx + x*scale:.2f} {cy + y*scale:.2f}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
        f'<rect width="100%" height="100%" fill="#faf8f5"/>'
        f'<path d="{" ".join(d_parts)}" fill="none" stroke="{stroke}" stroke-width="0.7" stroke-opacity="0.75"/>'
        f'</svg>'
    )
