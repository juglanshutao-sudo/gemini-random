"""Gosper Flowsnake 60-degree Hexagonal L-System Fractal Engine + SVG Export (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import math
from typing import List, Tuple


def expand_gosper(order: int) -> str:
    if order < 0 or order > 5:
        raise ValueError("order must be in [0, 5] to prevent 7^n blowup")
    seq = "A"
    for _ in range(order):
        out = []
        for ch in seq:
            if ch == "A":
                out.append("A-B--B+A++AA+B-")
            elif ch == "B":
                out.append("+A-BB--B-A++A+B")
            else:
                out.append(ch)
        seq = "".join(out)
    return seq


def generate_gosper_points(order: int, angle_deg: float = 60.0) -> List[Tuple[float, float]]:
    seq = expand_gosper(order)
    rad = math.radians(angle_deg)
    x = y = heading = 0.0
    pts = [(x, y)]
    for ch in seq:
        if ch in ("A", "B"):
            x += math.cos(heading); y += math.sin(heading); pts.append((x, y))
        elif ch == "+":
            heading += rad
        elif ch == "-":
            heading -= rad
    return pts


def estimate_box_dimension(points: List[Tuple[float, float]]) -> float:
    if len(points) < 8:
        raise ValueError("Need at least 8 points")
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    min_x, min_y = min(xs), min(ys)
    span = max(max(xs) - min_x, max(ys) - min_y, 1e-9)
    norm = [((x - min_x) / span, (y - min_y) / span) for x, y in points]
    lx, ly = [], []
    for g in (8, 16, 32, 64):
        boxes = {(min(g - 1, int(x * g)), min(g - 1, int(y * g))) for x, y in norm}
        lx.append(math.log(g)); ly.append(math.log(len(boxes)))
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / max(sum((a - mx) ** 2 for a in lx), 1e-12)


def export_svg(points: List[Tuple[float, float]], width: int = 800, height: int = 800) -> str:
    if width <= 0 or height <= 0:
        raise ValueError("SVG width and height must be positive")
    if not points:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="#090d12"/></svg>'
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx, dy = max_x - min_x, max_y - min_y
    pad = min(24.0, 0.1 * min(width, height))
    span = max(dx, dy, 1e-9)
    scale = (min(width, height) - 2.0 * pad) / span
    ox = (width - dx * scale) * 0.5
    oy = (height - dy * scale) * 0.5
    poly = " ".join(f"{ox + (x - min_x) * scale:.2f},{oy + (y - min_y) * scale:.2f}" for x, y in points)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="#090d12"/><polyline fill="none" stroke="#58a6ff" stroke-width="1.4" points="{poly}"/></svg>'


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gosper Flowsnake Hexagonal L-System Loom")
    ap.add_argument("--order", type=int, default=4)
    ap.add_argument("--angle", type=float, default=60.0)
    args = ap.parse_args()
    pts = generate_gosper_points(args.order, args.angle)
    dim = round(estimate_box_dimension(pts), 4) if len(pts) >= 8 else None
    print(json.dumps({"order": args.order, "segments": len(pts) - 1, "box_dim": dim}))
