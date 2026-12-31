import math
from typing import List, Tuple


def _check_depth(depth: int, hi: int):
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 0 or depth > hi:
        raise ValueError(f"depth must be an integer in [0, {hi}]")


def levy_c_points(depth: int) -> List[Tuple[float, float]]:
    _check_depth(depth, 14)
    pts = [(0.0, 0.0), (1.0, 0.0)]
    for _ in range(depth):
        nxt = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            mx = 0.5 * (x1 + x2) - 0.5 * (y2 - y1)
            my = 0.5 * (y1 + y2) + 0.5 * (x2 - x1)
            nxt.append((mx, my))
            nxt.append((x2, y2))
        pts = nxt
    return pts


def vicsek_squares(depth: int) -> List[Tuple[float, float, float]]:
    _check_depth(depth, 5)
    sqs = [(0.0, 0.0, 1.0)]
    for _ in range(depth):
        nxt = []
        for x, y, s in sqs:
            ns = s / 3.0
            for dx, dy in [(1, 1), (0, 1), (2, 1), (1, 0), (1, 2)]:
                nxt.append((x + dx * ns, y + dy * ns, ns))
        sqs = nxt
    return sqs


def sierpinski_carpet_squares(depth: int) -> List[Tuple[float, float, float]]:
    _check_depth(depth, 4)
    sqs = [(0.0, 0.0, 1.0)]
    for _ in range(depth):
        nxt = []
        for x, y, s in sqs:
            ns = s / 3.0
            for dx in range(3):
                for dy in range(3):
                    if dx == 1 and dy == 1:
                        continue
                    nxt.append((x + dx * ns, y + dy * ns, ns))
        sqs = nxt
    return sqs


def hausdorff_dimension(family: str) -> float:
    if family == "vicsek":
        return math.log(5.0) / math.log(3.0)
    if family == "carpet":
        return math.log(8.0) / math.log(3.0)
    if family == "levy":
        return 2.0
    raise ValueError(f"Unknown fractal family: {family}")


def export_svg(family: str, depth: int, size: int = 500) -> str:
    if family == "levy":
        pts = levy_c_points(depth)
        coords = " ".join(f"{(0.25 + 0.5 * x) * size:.2f},{(0.65 - 0.5 * y) * size:.2f}" for x, y in pts)
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}"><polyline fill="none" stroke="#38bdf8" stroke-width="1.5" points="{coords}"/></svg>'
    sqs = vicsek_squares(depth) if family == "vicsek" else sierpinski_carpet_squares(depth)
    color = "#34d399" if family == "vicsek" else "#f472b6"
    rects = "".join(f'<rect x="{x*size:.2f}" y="{y*size:.2f}" width="{s*size:.2f}" height="{s*size:.2f}" fill="{color}"/>' for x, y, s in sqs)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">{rects}</svg>'
