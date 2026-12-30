"""Parametric Japanese Kumiko geometric woodwork lattice generator & BOM cut-list engine."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class WoodStrip:
    x1: float
    y1: float
    x2: float
    y2: float
    role: str
    bevel_deg: float

    @property
    def length(self) -> float:
        return math.hypot(self.x2 - self.x1, self.y2 - self.y1)


def _triangle_strips(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    pattern: str,
) -> List[WoodStrip]:
    strips: List[WoodStrip] = [
        WoodStrip(p0[0], p0[1], p1[0], p1[1], "jigumi_frame", 60.0),
        WoodStrip(p1[0], p1[1], p2[0], p2[1], "jigumi_frame", 60.0),
        WoodStrip(p2[0], p2[1], p0[0], p0[1], "jigumi_frame", 60.0),
    ]
    cx = (p0[0] + p1[0] + p2[0]) / 3.0
    cy = (p0[1] + p1[1] + p2[1]) / 3.0
    m01 = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)
    m12 = ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)
    m20 = ((p2[0] + p0[0]) / 2.0, (p2[1] + p0[1]) / 2.0)

    if pattern == "asanoha":
        # Classic hemp-leaf: centroid to all 3 vertices (30 deg) + centroid to edge midpoints (60 deg)
        for v in (p0, p1, p2):
            strips.append(WoodStrip(cx, cy, v[0], v[1], "asanoha_spoke", 30.0))
        for m in (m01, m12, m20):
            strips.append(WoodStrip(cx, cy, m[0], m[1], "asanoha_hinge", 60.0))
    elif pattern == "goma":
        # Sesame pattern: inner inverted triangle connecting edge midpoints
        strips.append(WoodStrip(m01[0], m01[1], m12[0], m12[1], "goma_infill", 60.0))
        strips.append(WoodStrip(m12[0], m12[1], m20[0], m20[1], "goma_infill", 60.0))
        strips.append(WoodStrip(m20[0], m20[1], m01[0], m01[1], "goma_infill", 60.0))
    elif pattern == "sakura":
        # Blossom star: midpoints to centroid + inner hexagon chords
        for m in (m01, m12, m20):
            strips.append(WoodStrip(cx, cy, m[0], m[1], "sakura_petal", 60.0))
        for v, m_a, m_b in ((p0, m01, m20), (p1, m01, m12), (p2, m12, m20)):
            q_a = ((v[0] + m_a[0]) / 2.0, (v[1] + m_a[1]) / 2.0)
            q_b = ((v[0] + m_b[0]) / 2.0, (v[1] + m_b[1]) / 2.0)
            strips.append(WoodStrip(q_a[0], q_a[1], q_b[0], q_b[1], "sakura_bridge", 60.0))
    else:
        raise ValueError(f"Unsupported Kumiko pattern: {pattern}")

    return strips


def generate_kumiko_lattice(
    pattern: str = "asanoha",
    cols: int = 4,
    rows: int = 3,
    side_mm: float = 60.0,
) -> List[WoodStrip]:
    """Generate deduplicated Kumiko lattice segments for an equilateral triangular grid."""
    if cols <= 0 or rows <= 0 or side_mm <= 0:
        raise ValueError("cols, rows, and side_mm must be positive")
    h = side_mm * math.sqrt(3.0) / 2.0
    raw: List[WoodStrip] = []
    for r in range(rows):
        y0 = r * h
        y1 = (r + 1) * h
        for c in range(cols):
            x_base = c * side_mm + (0.5 * side_mm if r % 2 == 1 else 0.0)
            # Upward triangle
            p0 = (x_base, y1)
            p1 = (x_base + side_mm, y1)
            p2 = (x_base + 0.5 * side_mm, y0)
            raw.extend(_triangle_strips(p0, p1, p2, pattern))
            # Downward triangle
            q0 = (x_base + 0.5 * side_mm, y0)
            q1 = (x_base + 1.5 * side_mm, y0)
            q2 = (x_base + side_mm, y1)
            raw.extend(_triangle_strips(q0, q1, q2, pattern))

    # Deduplicate overlapping shared edges
    seen = set()
    unique: List[WoodStrip] = []
    for s in raw:
        a = (round(s.x1, 3), round(s.y1, 3))
        b = (round(s.x2, 3), round(s.y2, 3))
        key = (min(a, b), max(a, b))
        if key not in seen:
            seen.add(key)
            unique.append(s)
    return unique


def build_cut_list(strips: List[WoodStrip]) -> List[Dict[str, object]]:
    """Aggregate exact woodworking bill-of-materials grouped by role, length, and miter bevel angle."""
    buckets: Dict[Tuple[str, float, float], int] = {}
    for s in strips:
        key = (s.role, round(s.length, 2), s.bevel_deg)
        buckets[key] = buckets.get(key, 0) + 1
    return [
        {"role": role, "length_mm": length, "bevel_deg": bevel, "qty": qty}
        for (role, length, bevel), qty in sorted(buckets.items())
    ]


def export_svg(strips: List[WoodStrip], stroke_mm: float = 2.4, stroke_color: str = "#d9b382") -> str:
    if not strips:
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"></svg>'
    xs = [s.x1 for s in strips] + [s.x2 for s in strips]
    ys = [s.y1 for s in strips] + [s.y2 for s in strips]
    pad = 10.0
    min_x, max_x = min(xs) - pad, max(xs) + pad
    min_y, max_y = min(ys) - pad, max(ys) + pad
    w, h = max_x - min_x, max_y - min_y
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min_x:.2f} {min_y:.2f} {w:.2f} {h:.2f}">',
        f'<rect x="{min_x:.2f}" y="{min_y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="#1b1612"/>',
    ]
    for s in strips:
        lines.append(
            f'<line x1="{s.x1:.2f}" y1="{s.y1:.2f}" x2="{s.x2:.2f}" y2="{s.y2:.2f}" '
            f'stroke="{stroke_color}" stroke-width="{stroke_mm:.2f}" stroke-linecap="round"/>'
        )
    lines.append("</svg>")
    return "\n".join(lines)
