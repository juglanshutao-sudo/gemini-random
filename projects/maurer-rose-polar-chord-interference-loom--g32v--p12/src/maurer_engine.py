"""Maurer Rose polar geometry, chord-length spectrum, and SVG generator (V2)."""
from __future__ import annotations
import math
from typing import Dict, List, Tuple


def maurer_points(n: int, d: int, steps: int = 360) -> List[Tuple[float, float]]:
    if steps < 1:
        raise ValueError("steps must be >= 1")
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        theta = math.radians(k * d)
        r = math.sin(n * theta)
        pts.append((r * math.cos(theta), r * math.sin(theta)))
    return pts


def analyze_maurer(n: int, d: int, steps: int = 360) -> Dict[str, object]:
    pts = maurer_points(n, d, steps)
    lengths = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(steps)]
    period = 360 // math.gcd(360, abs(d)) if d != 0 else 1
    an = abs(n)
    petals = 0 if an == 0 else (an if (an % 2 == 1) else 2 * an)
    total = sum(lengths)
    return {
        "n": n,
        "d": d,
        "petals": petals,
        "angular_period": period,
        "total_chord_length": round(total, 4),
        "mean_chord_length": round(total / len(lengths), 4),
        "max_chord_length": round(max(lengths), 4),
        "degenerate": total < 1e-9,
    }


def export_svg(n: int, d: int, size: int = 600, steps: int = 360) -> str:
    if size <= 0:
        raise ValueError("size must be > 0")
    pts = maurer_points(n, d, steps)
    half = size / 2.0
    scale = size * 0.44
    coords = " ".join(f"{half + x * scale:.2f},{half - y * scale:.2f}" for x, y in pts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<rect width="100%" height="100%" fill="#090d16"/>'
        f'<polyline fill="none" stroke="#38bdf8" stroke-width="1.2" points="{coords}"/>'
        f'</svg>'
    )
