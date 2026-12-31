"""Penrose P3 Rhombus (Robinson Triangle Inflation) Aperiodic Tiling Engine + SVG."""
from __future__ import annotations
import cmath, math
from typing import List, Tuple

PHI = (1.0 + math.sqrt(5.0)) / 2.0
Tri = Tuple[int, complex, complex, complex]  # (color: 0=acute/thin, 1=obtuse/thick, A, B, C)


def initial_sun_wheel(radius: float = 200.0) -> List[Tri]:
    if isinstance(radius, bool) or not math.isfinite(radius) or radius <= 0.0:
        raise ValueError("radius must be finite > 0")
    tris: List[Tri] = []
    for i in range(10):
        b = cmath.rect(radius, (2 * i - 1) * math.pi / 10.0)
        c = cmath.rect(radius, (2 * i + 1) * math.pi / 10.0)
        if i % 2 == 0:
            b, c = c, b
        tris.append((0, 0j, b, c))
    return tris


def inflate_once(tris: List[Tri]) -> List[Tri]:
    out: List[Tri] = []
    for color, a, b, c in tris:
        if color == 0:
            p = a + (b - a) / PHI
            out.append((0, c, p, b))
            out.append((1, p, c, a))
        else:
            q = b + (a - b) / PHI
            r = b + (c - b) / PHI
            out.append((1, r, c, a))
            out.append((1, q, r, b))
            out.append((0, r, q, a))
    return out


def generate_penrose(generations: int = 4, radius: float = 200.0) -> List[Tri]:
    if isinstance(generations, bool) or not isinstance(generations, int) or not (0 <= generations <= 7):
        raise ValueError("generations must be int in [0, 7]")
    tris = initial_sun_wheel(radius)
    for _ in range(generations):
        tris = inflate_once(tris)
    return tris


def penrose_svg(generations: int = 3, radius: float = 200.0) -> str:
    tris = generate_penrose(generations, radius)
    s = radius * 2.2
    ox = oy = s * 0.5
    polys = []
    for col, a, b, c in tris:
        fill = "#38bdf8" if col == 0 else "#f472b6"
        pts = f"{a.real + ox:.1f},{a.imag + oy:.1f} {b.real + ox:.1f},{b.imag + oy:.1f} {c.real + ox:.1f},{c.imag + oy:.1f}"
        polys.append(f'<polygon points="{pts}" fill="{fill}" stroke="#0f172a" stroke-width="0.6"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{s:.0f}" height="{s:.0f}" viewBox="0 0 {s:.0f} {s:.0f}">' + "".join(polys) + "</svg>"
