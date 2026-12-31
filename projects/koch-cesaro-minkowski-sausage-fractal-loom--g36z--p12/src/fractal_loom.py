import math
from typing import List, Tuple

FAMILIES = {
    "koch": ("F", {"F": "F+F--F+F"}, 60.0, math.log(4) / math.log(3)),
    "cesaro": ("F", {"F": "F+F--F+F"}, 85.0, math.log(4) / math.log(2 + 2 * math.cos(math.radians(85.0)))),
    "minkowski": ("F", {"F": "F+F-F-FF+F+F-F"}, 90.0, 1.5),
}

def generate_points(family: str, order: int) -> List[Tuple[float, float]]:
    if family not in FAMILIES:
        raise ValueError(f"Unknown family: {family}")
    if isinstance(order, bool) or not isinstance(order, int) or order < 0 or order > 5:
        raise ValueError("Order must be an integer in [0, 5]")
    axiom, rules, deg, _ = FAMILIES[family]
    seq = axiom
    for _ in range(order):
        seq = "".join(rules.get(ch, ch) for ch in seq)
    x, y, ang = 0.0, 0.0, 0.0
    pts = [(x, y)]
    rad = math.radians(deg)
    for ch in seq:
        if ch == "F":
            x += math.cos(ang); y += math.sin(ang)
            pts.append((x, y))
        elif ch == "+":
            ang += rad
        elif ch == "-":
            ang -= rad
    return pts

def hausdorff_dimension(family: str) -> float:
    if family not in FAMILIES:
        raise ValueError(f"Unknown family: {family}")
    return FAMILIES[family][3]

def export_svg(pts: List[Tuple[float, float]], width: int = 800, height: int = 500, pad: float = 24.0) -> str:
    if not pts:
        raise ValueError("Point list must be non-empty")
    if width <= 2 * pad or height <= 2 * pad:
        raise ValueError("SVG width and height must exceed 2 * pad")
    if any(not (math.isfinite(x) and math.isfinite(y)) for x, y in pts):
        raise ValueError("All coordinates must be finite")
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    minx, maxx = min(xs), max(xs); miny, maxy = min(ys), max(ys)
    dx = max(maxx - minx, 1e-9); dy = max(maxy - miny, 1e-9)
    scale = min((width - 2 * pad) / dx, (height - 2 * pad) / dy)
    ox = (width - dx * scale) / 2.0 - minx * scale
    oy = (height - dy * scale) / 2.0 + maxy * scale
    coords = " ".join(f"{x * scale + ox:.2f},{oy - y * scale:.2f}" for x, y in pts)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><polyline fill="none" stroke="#38bdf8" stroke-width="1.5" points="{coords}"/></svg>'
