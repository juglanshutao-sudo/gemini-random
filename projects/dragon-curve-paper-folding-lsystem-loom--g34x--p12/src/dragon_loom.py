"""Heighway, Twin-Dragon, Terdragon & Levy-C L-System fractal geometry engine (V2 parity)."""
from __future__ import annotations
import argparse
import json
import math
from typing import List, Tuple


def paper_fold_turns(order: int) -> List[int]:
    if order < 0 or order > 18:
        raise ValueError("order must be in [0, 18]")
    turns: List[int] = []
    for _ in range(order):
        turns = turns + [1] + [-t for t in reversed(turns)]
    return turns


def generate_dragon_points(order: int, variant: str = "heighway", fold_angle_deg: float = 90.0) -> List[Tuple[float, float]]:
    rad = math.radians(fold_angle_deg)
    if variant in ("heighway", "twindragon"):
        turns = paper_fold_turns(order)
        def _trace(start_h: float):
            x, y, heading = 0.0, 0.0, start_h
            pts = [(x, y)]
            for t in turns:
                x += math.cos(heading); y += math.sin(heading)
                pts.append((x, y))
                heading += t * rad
            x += math.cos(heading); y += math.sin(heading)
            pts.append((x, y))
            return pts
        if variant == "heighway":
            return _trace(0.0)
        # Twin-dragon concatenates two antipodal Heighway dragons
        return _trace(0.0) + _trace(math.pi)
    elif variant == "levy_c":
        if order > 13:
            raise ValueError("levy_c order capped at 13 to prevent exponential blowup")
        seq = "F"
        for _ in range(order):
            seq = seq.replace("F", "+F--F+")
        x, y, heading = 0.0, 0.0, 0.0
        pts = [(x, y)]
        step_ang = math.radians(fold_angle_deg * 0.5)
        for ch in seq:
            if ch == "+": heading += step_ang
            elif ch == "-": heading -= step_ang
            elif ch == "F":
                x += math.cos(heading); y += math.sin(heading)
                pts.append((x, y))
        return pts
    elif variant == "terdragon":
        if order > 9:
            raise ValueError("terdragon order capped at 9 to prevent 3^n blowup")
        seq = "F"
        for _ in range(order):
            seq = seq.replace("F", "F+F-F")
        x, y, heading = 0.0, 0.0, 0.0
        pts = [(x, y)]
        ang = math.radians(120.0 * (fold_angle_deg / 90.0))
        for ch in seq:
            if ch == "+": heading += ang
            elif ch == "-": heading -= ang
            elif ch == "F":
                x += math.cos(heading); y += math.sin(heading)
                pts.append((x, y))
        return pts
    raise ValueError(f"Unknown variant: {variant}")


def estimate_box_dimension(points: List[Tuple[float, float]]) -> float:
    if len(points) < 4:
        raise ValueError("Need at least 4 points to estimate box-counting dimension")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    min_x, min_y = min(xs), min(ys)
    norm = [((x - min_x) / span, (y - min_y) / span) for x, y in points]
    grids = [8, 16, 32, 64]
    log_inv_e, log_n = [], []
    for g in grids:
        boxes = {(min(g - 1, int(x * g)), min(g - 1, int(y * g))) for x, y in norm}
        log_inv_e.append(math.log(g))
        log_n.append(math.log(len(boxes)))
    mx = sum(log_inv_e) / len(log_inv_e)
    my = sum(log_n) / len(log_n)
    num = sum((a - mx) * (b - my) for a, b in zip(log_inv_e, log_n))
    den = sum((a - mx) ** 2 for a in log_inv_e)
    return num / max(den, 1e-12)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Dragon Curve L-System Engine")
    ap.add_argument("--variant", choices=["heighway", "twindragon", "levy_c", "terdragon"], default="heighway")
    ap.add_argument("--order", type=int, default=10)
    args = ap.parse_args()
    pts = generate_dragon_points(args.order, args.variant)
    print(json.dumps({"variant": args.variant, "order": args.order, "points": len(pts), "box_dim": round(estimate_box_dimension(pts), 4)}))
