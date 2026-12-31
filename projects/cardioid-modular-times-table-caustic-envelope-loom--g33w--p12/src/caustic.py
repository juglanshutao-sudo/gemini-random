"""Modular multiplication circle times-table cardioid/nephroid caustic generator & SVG exporter."""
from __future__ import annotations
import math
from typing import List, Tuple


def generate_chords(n_points: int, multiplier: float, radius: float = 200.0) -> List[Tuple[float, float, float, float]]:
    if n_points < 3:
        raise ValueError("n_points must be >= 3")
    chords = []
    step = 2.0 * math.pi / n_points
    for i in range(n_points):
        a1 = i * step
        a2 = (multiplier * i) * step
        chords.append((radius * math.cos(a1), radius * math.sin(a1), radius * math.cos(a2), radius * math.sin(a2)))
    return chords


def caustic_invariants(n_points: int, multiplier: float) -> dict:
    chords = generate_chords(n_points, multiplier, radius=1.0)
    total_len = sum(math.hypot(x2 - x1, y2 - y1) for x1, y1, x2, y2 in chords)
    is_int = abs(multiplier - round(multiplier)) < 1e-9
    cusps = abs(int(round(multiplier)) - 1) if is_int else None
    g = math.gcd(int(round(abs(multiplier))), n_points) if is_int else None
    return {
        "n_points": n_points,
        "multiplier": multiplier,
        "cusps": cusps,
        "gcd_m_n": g,
        "is_permutation": (g == 1) if g is not None else False,
        "total_chord_length": round(total_len, 4),
    }


def export_svg(n_points: int, multiplier: float, size: int = 500) -> str:
    r = size * 0.44
    cx = cy = size / 2.0
    chords = generate_chords(n_points, multiplier, radius=r)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="background:#090d16">',
        f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#1e293b" stroke-width="1"/>',
    ]
    for idx, (x1, y1, x2, y2) in enumerate(chords):
        hue = int((idx / n_points) * 360)
        lines.append(f'  <line x1="{cx+x1:.2f}" y1="{cy+y1:.2f}" x2="{cx+x2:.2f}" y2="{cy+y2:.2f}" stroke="hsl({hue},85%,62%)" stroke-opacity="0.6" stroke-width="0.9"/>')
    lines.append("</svg>")
    return "\n".join(lines)
