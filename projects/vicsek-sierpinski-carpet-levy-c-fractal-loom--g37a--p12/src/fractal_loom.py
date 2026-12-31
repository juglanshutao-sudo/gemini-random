import math
from typing import List, Tuple


def levy_c_points(depth: int) -> List[Tuple[float, float]]:
    if depth < 0 or depth > 14:
        raise ValueError("depth must be in [0, 14]")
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
    if depth < 0 or depth > 5:
        raise ValueError("depth must be in [0, 5]")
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
    if depth < 0 or depth > 4:
        raise ValueError("depth must be in [0, 4]")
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
