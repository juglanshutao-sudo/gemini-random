"""Heighway Dragon, Twin-Dragon, Terdragon & Levy-C L-System fractal geometry engine."""
from __future__ import annotations
import math
from typing import Dict, List, Tuple


def paper_fold_turns(order: int) -> List[int]:
    """Generate exact Heighway paper-folding turn sequence (+1 = Left, -1 = Right) of length 2^order - 1."""
    if order < 0 or order > 18:
        raise ValueError("order must be in [0, 18]")
    turns: List[int] = []
    for _ in range(order):
        turns = turns + [1] + [-t for t in reversed(turns)]
    return turns


def generate_dragon_points(order: int, variant: str = "heighway", fold_angle_deg: float = 90.0) -> List[Tuple[float, float]]:
    """Compute polyline vertices for Heighway Dragon, Levy-C, or Terdragon."""
    rad = math.radians(fold_angle_deg)
    if variant == "heighway":
        turns = paper_fold_turns(order)
        x, y, heading = 0.0, 0.0, 0.0
        pts = [(x, y)]
        for t in turns:
            x += math.cos(heading)
            y += math.sin(heading)
            pts.append((x, y))
            heading += t * rad
        x += math.cos(heading)
        y += math.sin(heading)
        pts.append((x, y))
        return pts
    elif variant == "levy_c":
        # L-system: F -> +F--F+
        seq = "F"
        for _ in range(min(order, 13)):
            seq = seq.replace("F", "+F--F+")
        x, y, heading = 0.0, 0.0, 0.0
        pts = [(x, y)]
        step_ang = math.radians(fold_angle_deg * 0.5)
        for ch in seq:
            if ch == "+":
                heading += step_ang
            elif ch == "-":
                heading -= step_ang
            elif ch == "F":
                x += math.cos(heading)
                y += math.sin(heading)
                pts.append((x, y))
        return pts
    elif variant == "terdragon":
        # F -> F+F-F with 120 deg
        seq = "F"
        for _ in range(min(order, 9)):
            seq = seq.replace("F", "F+F-F")
        x, y, heading = 0.0, 0.0, 0.0
        pts = [(x, y)]
        ang = math.radians(120.0 * (fold_angle_deg / 90.0))
        for ch in seq:
            if ch == "+":
                heading += ang
            elif ch == "-":
                heading -= ang
            elif ch == "F":
                x += math.cos(heading)
                y += math.sin(heading)
                pts.append((x, y))
        return pts
    raise ValueError(f"Unknown variant: {variant}")


def estimate_box_dimension(points: List[Tuple[float, float]]) -> float:
    """Estimate Minkowski-Bouligand box-counting fractal dimension from normalized points."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    min_x, min_y = min(xs), min(ys)
    norm = [((x - min_x) / span, (y - min_y) / span) for x, y in points]
    grids = [8, 16, 32, 64]
    log_inv_e = []
    log_n = []
    for g in grids:
        boxes = {(min(g - 1, int(x * g)), min(g - 1, int(y * g))) for x, y in norm}
        log_inv_e.append(math.log(g))
        log_n.append(math.log(len(boxes)))
    # Linear regression slope
    mx = sum(log_inv_e) / len(log_inv_e)
    my = sum(log_n) / len(log_n)
    num = sum((a - mx) * (b - my) for a, b in zip(log_inv_e, log_n))
    den = sum((a - mx) ** 2 for a in log_inv_e)
    return num / max(den, 1e-12)
