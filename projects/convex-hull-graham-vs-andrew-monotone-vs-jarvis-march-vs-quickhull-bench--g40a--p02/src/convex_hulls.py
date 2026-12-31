"""2D Convex Hull Engines: Graham Scan, Andrew Monotone Chain, Jarvis March, Quickhull."""
from __future__ import annotations
import math
from typing import List, Tuple
import numpy as np

Pt = Tuple[float, float]


def _cross(o: Pt, a: Pt, b: Pt) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def make_point_cloud(n: int, dist: str = "disk", seed: int = 0) -> List[Pt]:
    rng = np.random.default_rng(int(seed))
    if dist == "disk":
        ang = rng.uniform(0.0, 2.0 * np.pi, size=n)
        rad = np.sqrt(rng.uniform(0.0, 1.0, size=n))
        return list(zip((rad * np.cos(ang)).tolist(), (rad * np.sin(ang)).tolist()))
    if dist == "circle":
        ang = rng.uniform(0.0, 2.0 * np.pi, size=n)
        return list(zip(np.cos(ang).tolist(), np.sin(ang).tolist()))
    pts = rng.normal(0.0, 1.0, size=(n, 2))
    return [(float(x), float(y)) for x, y in pts]


def andrew_monotone_chain(pts: List[Pt]) -> List[Pt]:
    sp = sorted(set(pts))
    if len(sp) <= 2:
        return sp
    lower: List[Pt] = []
    for p in sp:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: List[Pt] = []
    for p in reversed(sp):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def graham_scan(pts: List[Pt]) -> List[Pt]:
    uniq = list(set(pts))
    if len(uniq) <= 2:
        return sorted(uniq)
    pivot = min(uniq, key=lambda p: (p[1], p[0]))
    px, py = pivot
    rest = [p for p in uniq if p != pivot]
    rest.sort(key=lambda p: (math.atan2(p[1] - py, p[0] - px), (p[0] - px) ** 2 + (p[1] - py) ** 2))
    hull = [pivot]
    for p in rest:
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], p) <= 0.0:
            hull.pop()
        hull.append(p)
    return hull


def jarvis_march(pts: List[Pt]) -> List[Pt]:
    uniq = list(set(pts))
    if len(uniq) <= 2:
        return sorted(uniq)
    start = min(uniq, key=lambda p: (p[0], p[1]))
    hull: List[Pt] = []
    cur = start
    while True:
        hull.append(cur)
        nxt = uniq[0] if uniq[0] != cur else uniq[1]
        for cand in uniq:
            if cand == cur or cand == nxt:
                continue
            cr = _cross(cur, nxt, cand)
            if cr < 0.0:
                nxt = cand
            elif cr == 0.0:
                d_cand = (cand[0] - cur[0]) ** 2 + (cand[1] - cur[1]) ** 2
                d_nxt = (nxt[0] - cur[0]) ** 2 + (nxt[1] - cur[1]) ** 2
                if d_cand > d_nxt:
                    nxt = cand
        cur = nxt
        if cur == start or len(hull) > len(uniq):
            break
    return hull


def quickhull(pts: List[Pt]) -> List[Pt]:
    uniq = list(set(pts))
    if len(uniq) <= 2:
        return sorted(uniq)
    left = min(uniq, key=lambda p: (p[0], p[1]))
    right = max(uniq, key=lambda p: (p[0], p[1]))

    def _build(a: Pt, b: Pt, subset: List[Pt]) -> List[Pt]:
        if not subset:
            return []
        best_p = max(subset, key=lambda p: _cross(a, b, p))
        s1 = [p for p in subset if _cross(a, best_p, p) > 0.0]
        s2 = [p for p in subset if _cross(best_p, b, p) > 0.0]
        return _build(a, best_p, s1) + [best_p] + _build(best_p, b, s2)

    above = [p for p in uniq if _cross(left, right, p) > 0.0]
    below = [p for p in uniq if _cross(right, left, p) > 0.0]
    upper = [left] + _build(left, right, above)
    lower = [right] + _build(right, left, below)
    # Return CCW order
    return list(reversed(upper + lower))


def hull_area(hull: List[Pt]) -> float:
    m = len(hull)
    if m < 3:
        return 0.0
    s = 0.0
    for i in range(m):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % m]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5
