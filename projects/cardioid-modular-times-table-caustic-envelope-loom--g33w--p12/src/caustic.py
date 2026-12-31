from typing import Dict, List, Tuple
import math


def generate_chords(n_points: int, multiplier: float, radius: float = 240.0) -> List[Tuple[float, float, float, float]]:
    if n_points < 2:
        raise ValueError("n_points must be >= 2.")
    if not (math.isfinite(multiplier) and math.isfinite(radius) and radius > 0.0):
        raise ValueError("multiplier must be finite and radius must be > 0.")
    chords = []
    for i in range(n_points):
        a1 = 2.0 * math.pi * i / n_points
        a2 = 2.0 * math.pi * ((multiplier * i) % n_points) / n_points
        chords.append((radius * math.cos(a1), radius * math.sin(a1), radius * math.cos(a2), radius * math.sin(a2)))
    return chords


def caustic_invariants(multiplier: float) -> Dict[str, float]:
    if not math.isfinite(multiplier):
        raise ValueError("multiplier must be finite.")
    if abs(multiplier) < 1e-12:
        return {"multiplier": 0.0, "cusps": 0.0, "inner_caustic_radius_ratio": 0.0}
    cusps = abs(multiplier - 1.0)
    inner_r = abs((multiplier - 1.0) / (multiplier + 1.0)) if abs(multiplier + 1.0) > 1e-9 else 0.0
    return {"multiplier": multiplier, "cusps": round(cusps, 4), "inner_caustic_radius_ratio": round(inner_r, 4)}


def export_svg(n_points: int, multiplier: float, radius: float = 240.0) -> str:
    chords = generate_chords(n_points, multiplier, radius)
    size = int(radius * 2 + 40)
    cx = cy = size / 2
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">',
        f'<rect width="100%" height="100%" fill="#020617"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#334155" stroke-width="1"/>',
    ]
    for x1, y1, x2, y2 in chords:
        lines.append(f'<line x1="{cx+x1:.2f}" y1="{cy+y1:.2f}" x2="{cx+x2:.2f}" y2="{cy+y2:.2f}" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="0.9"/>')
    lines.append("</svg>")
    return "\n".join(lines)
