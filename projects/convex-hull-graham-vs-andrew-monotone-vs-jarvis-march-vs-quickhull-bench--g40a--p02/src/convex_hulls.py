import math
import numpy as np


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _canonicalize_hull(hull):
    if len(hull) <= 1:
        return list(hull)
    if len(hull) == 2:
        return sorted(hull)
    # Ensure CCW orientation
    area2 = sum(
        hull[i][0] * hull[(i + 1) % len(hull)][1] - hull[(i + 1) % len(hull)][0] * hull[i][1]
        for i in range(len(hull))
    )
    if area2 < 0.0:
        hull = list(reversed(hull))
    # Rotate so lex-min (x, y) is first
    start = min(range(len(hull)), key=lambda i: hull[i])
    return hull[start:] + hull[:start]


def make_point_cloud(n, dist="disk", seed=0):
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0")
    if dist not in ("disk", "circle", "gaussian"):
        raise ValueError(f"Unknown distribution: {dist}")
    rng = np.random.default_rng(seed)
    if dist == "disk":
        ang = rng.uniform(0.0, 2.0 * np.pi, n)
        rad = np.sqrt(rng.uniform(0.0, 1.0, n))
        return list(zip((rad * np.cos(ang)).tolist(), (rad * np.sin(ang)).tolist()))
    if dist == "circle":
        ang = rng.uniform(0.0, 2.0 * np.pi, n)
        return list(zip(np.cos(ang).tolist(), np.sin(ang).tolist()))
    xs = rng.standard_normal(n).tolist()
    ys = rng.standard_normal(n).tolist()
    return list(zip(xs, ys))


def andrew_monotone(pts):
    pts = sorted(set(pts))
    if len(pts) <= 1:
        return pts
    lower = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return _canonicalize_hull(lower[:-1] + upper[:-1])


def graham_scan(pts):
    pts = list(set(pts))
    if len(pts) <= 1:
        return pts
    p0 = min(pts, key=lambda p: (p[1], p[0]))
    rest = [p for p in pts if p != p0]
    rest.sort(key=lambda p: (math.atan2(p[1] - p0[1], p[0] - p0[0]), (p[0] - p0[0])**2 + (p[1] - p0[1])**2))
    hull = [p0]
    for p in rest:
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], p) <= 0.0:
            hull.pop()
        hull.append(p)
    return _canonicalize_hull(hull)


def jarvis_march(pts):
    pts = list(set(pts))
    n = len(pts)
    if n <= 1:
        return pts
    start = min(pts, key=lambda p: (p[0], p[1]))
    hull = []
    curr = start
    while True:
        hull.append(curr)
        nxt = pts[0] if pts[0] != curr else pts[1]
        for cand in pts:
            if cand == curr or cand == nxt:
                continue
            c = _cross(curr, nxt, cand)
            if c > 0.0:
                nxt = cand
            elif c == 0.0:
                d_nxt = (nxt[0] - curr[0])**2 + (nxt[1] - curr[1])**2
                d_cand = (cand[0] - curr[0])**2 + (cand[1] - curr[1])**2
                if d_cand > d_nxt:
                    nxt = cand
        curr = nxt
        if curr == start or len(hull) > n:
            break
    return _canonicalize_hull(hull)


def quickhull(pts):
    pts = list(set(pts))
    if len(pts) <= 2:
        return _canonicalize_hull(pts)
    left = min(pts, key=lambda p: (p[0], p[1]))
    right = max(pts, key=lambda p: (p[0], p[1]))

    def _build_iter(a, b, subset):
        # Iterative Quickhull with single-pass farthest point + partition
        res = []
        stack = [(a, b, subset)]
        while stack:
            pa, pb, sub = stack.pop()
            if not sub:
                continue
            if len(sub) == 1:
                res.append(sub[0])
                continue
            ax, ay = pa
            bx, by = pb
            dx, dy = bx - ax, by - ay
            far = None
            best_c = -1.0
            for p in sub:
                c = dx * (p[1] - ay) - dy * (p[0] - ax)
                if c > best_c:
                    best_c = c
                    far = p
            fx, fy = far
            s1, s2 = [], []
            d1x, d1y = fx - ax, fy - ay
            d2x, d2y = bx - fx, by - fy
            for p in sub:
                if p == far:
                    continue
                if d1x * (p[1] - ay) - d1y * (p[0] - ax) > 0.0:
                    s1.append(p)
                elif d2x * (p[1] - fy) - d2y * (p[0] - fx) > 0.0:
                    s2.append(p)
            stack.append((far, pb, s2))
            stack.append((pa, far, [far]))
            stack.append((pa, far, s1))
        return res

    above, below = [], []
    lx, ly = left
    rx, ry = right
    dx, dy = rx - lx, ry - ly
    for p in pts:
        if p == left or p == right:
            continue
        c = dx * (p[1] - ly) - dy * (p[0] - lx)
        if c > 0.0:
            above.append(p)
        elif c < 0.0:
            below.append(p)
    upper = [left] + _build_iter(left, right, above)
    lower = [right] + _build_iter(right, left, below)
    return _canonicalize_hull(upper + lower)


def hull_area(hull):
    if len(hull) < 3:
        return 0.0
    s = 0.0
    for i in range(len(hull)):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % len(hull)]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

andrew_monotone_chain = andrew_monotone
