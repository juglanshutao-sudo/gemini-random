"""Maurer Rose polar geometry, chord-length spectrum, and SVG generator.

For integer parameters (n, d), vertices are k = 0..360 with theta_k = (k * d) deg,
r_k = sin(n * theta_k).
"""
from __future__ import annotations
import math
from typing import Dict, List, Tuple


def maurer_points(n: int, d: int, steps: int = 360) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        theta = math.radians(k * d)
        r = math.sin(n * theta)
        pts.append((r * math.cos(theta), r * math.sin(theta)))
    return pts


def rose_curve_points(n: int, samples: int = 720) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for i in range(samples + 1):
        theta = 2.0 * math.pi * i / samples
        r = math.sin(n * theta)
        pts.append((r * math.cos(theta), r * math.sin(theta)))
    return pts


def analyze_maurer(n: int, d: int) -> Dict[str, float]:
    pts = maurer_points(n, d, 360)
    lengths = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(360)]
    period = 360 // math.gcd(360, abs(d)) if d != 0 else 1
    petals = n if (n % 2 == 1) else 2 * n
    return {
        "n": n,
        "d": d,
        "petals": petals,
        "angular_period": period,
        "total_chord_length": round(sum(lengths), 4),
        "mean_chord_length": round(sum(lengths) / len(lengths), 4),
        "max_chord_length": round(max(lengths), 4),
    }


def export_svg(n: int, d: int, size: int = 600) -> str:
    pts = maurer_points(n, d, 360)
    half = size / 2.0
    scale = size * 0.44
    coords = " ".join(f"{half + x * scale:.2f},{half - y * scale:.2f}" for x, y in pts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<rect width="100%" height="100%" fill="#090d16"/>'
        f'<polyline fill="none" stroke="#38bdf8" stroke-width="1.2" points="{coords}"/>'
        f'</svg>'
    )
