import math, random

EPS = 1e-9

def _validate_points(points):
    pts = []
    for p in points:
        x, y = float(p[0]), float(p[1])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("All point coordinates must be finite")
        pts.append((x, y))
    return pts

def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def in_circle(c, p):
    if c is None:
        return False
    tol = EPS * (1.0 + c[2])
    return _dist((c[0], c[1]), p) <= c[2] + tol

def circle_from_2(a, b):
    cx = 0.5 * (a[0] + b[0]); cy = 0.5 * (a[1] + b[1])
    return (cx, cy, 0.5 * _dist(a, b))

def circle_from_3(a, b, c):
    # Translate by origin a for numerical stability on large coordinates
    bx, by = b[0] - a[0], b[1] - a[1]
    cx, cy = c[0] - a[0], c[1] - a[1]
    d = 2.0 * (bx * cy - by * cx)
    if abs(d) < 1e-12:
        pairs = [circle_from_2(a, b), circle_from_2(b, c), circle_from_2(a, c)]
        return max(pairs, key=lambda circ: circ[2])
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ux = (cy * b2 - by * c2) / d + a[0]
    uy = (bx * c2 - cx * b2) / d + a[1]
    return (ux, uy, _dist((ux, uy), a))

def welzl_mec(points, seed=42):
    pts = _validate_points(points)
    if not pts:
        return (0.0, 0.0, 0.0), []
    rng = random.Random(seed)
    rng.shuffle(pts)
    c = (pts[0][0], pts[0][1], 0.0)
    support = [pts[0]]
    for i in range(1, len(pts)):
        p = pts[i]
        if not in_circle(c, p):
            c = (p[0], p[1], 0.0); support = [p]
            for j in range(i):
                q = pts[j]
                if not in_circle(c, q):
                    c = circle_from_2(p, q); support = [p, q]
                    for k in range(j):
                        r = pts[k]
                        if not in_circle(c, r):
                            c = circle_from_3(p, q, r); support = [p, q, r]
    return c, support

def brute_force_mec(points):
    pts = _validate_points(points)
    n = len(pts)
    if n == 0: return (0.0, 0.0, 0.0)
    if n == 1: return (pts[0][0], pts[0][1], 0.0)
    best = None
    for i in range(n):
        for j in range(i + 1, n):
            cand = circle_from_2(pts[i], pts[j])
            if all(in_circle(cand, p) for p in pts):
                if best is None or cand[2] < best[2]: best = cand
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                cand = circle_from_3(pts[i], pts[j], pts[k])
                if all(in_circle(cand, p) for p in pts):
                    if best is None or cand[2] < best[2]: best = cand
    return best
