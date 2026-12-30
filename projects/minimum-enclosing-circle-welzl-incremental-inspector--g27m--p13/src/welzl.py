import math, random

EPS = 1e-9

def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def in_circle(c, p):
    if c is None:
        return False
    return _dist((c[0], c[1]), p) <= c[2] + EPS

def circle_from_2(a, b):
    cx = 0.5 * (a[0] + b[0])
    cy = 0.5 * (a[1] + b[1])
    return (cx, cy, 0.5 * _dist(a, b))

def circle_from_3(a, b, c):
    ax, ay = a; bx, by = b; cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        # Collinear fallback: widest pair
        pairs = [circle_from_2(a, b), circle_from_2(b, c), circle_from_2(a, c)]
        return max(pairs, key=lambda circ: circ[2])
    ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d
    uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d
    return (ux, uy, _dist((ux, uy), a))

def welzl_mec(points, seed=42):
    pts = list(points)
    if not pts:
        return (0.0, 0.0, 0.0), []
    rng = random.Random(seed)
    rng.shuffle(pts)
    # Iterative randomized incremental Welzl (avoids recursion limit on large N)
    c = (pts[0][0], pts[0][1], 0.0)
    support = [pts[0]]
    for i in range(1, len(pts)):
        p = pts[i]
        if not in_circle(c, p):
            c = (p[0], p[1], 0.0)
            support = [p]
            for j in range(i):
                q = pts[j]
                if not in_circle(c, q):
                    c = circle_from_2(p, q)
                    support = [p, q]
                    for k in range(j):
                        r = pts[k]
                        if not in_circle(c, r):
                            c = circle_from_3(p, q, r)
                            support = [p, q, r]
    return c, support

def brute_force_mec(points):
    pts = list(points)
    n = len(pts)
    if n == 0:
        return (0.0, 0.0, 0.0)
    if n == 1:
        return (pts[0][0], pts[0][1], 0.0)
    best = None
    for i in range(n):
        for j in range(i + 1, n):
            cand = circle_from_2(pts[i], pts[j])
            if all(in_circle(cand, p) for p in pts):
                if best is None or cand[2] < best[2]:
                    best = cand
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                cand = circle_from_3(pts[i], pts[j], pts[k])
                if all(in_circle(cand, p) for p in pts):
                    if best is None or cand[2] < best[2]:
                        best = cand
    return best
