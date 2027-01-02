import math

def convex_hull(points):
    clean = []
    for x, y in points:
        fx, fy = float(x), float(y)
        if not (math.isfinite(fx) and math.isfinite(fy)):
            raise ValueError("Non-finite point")
        clean.append((fx, fy))
    pts = sorted(set(clean))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]

def min_area_bounding_box(points):
    hull = convex_hull(points)
    m = len(hull)
    if m == 0:
        raise ValueError("Empty point set")
    if m == 1:
        x, y = hull[0]
        return {"area": 0.0, "width": 0.0, "height": 0.0, "corners": [(x, y)] * 4, "hull": hull}
    if m == 2:
        (x1, y1), (x2, y2) = hull
        d = math.hypot(x2 - x1, y2 - y1)
        return {"area": 0.0, "width": d, "height": 0.0, "corners": [(x1, y1), (x2, y2), (x2, y2), (x1, y1)], "hull": hull}
    best = None
    for i in range(m):
        p1, p2 = hull[i], hull[(i + 1) % m]
        ex, ey = p2[0] - p1[0], p2[1] - p1[1]
        elen = math.hypot(ex, ey)
        if elen < 1e-12:
            continue
        ux, uy = ex / elen, ey / elen
        vx, vy = -uy, ux
        min_u = min_v = float("inf")
        max_u = max_v = float("-inf")
        for x, y in hull:
            pu = x * ux + y * uy
            pv = x * vx + y * vy
            if pu < min_u: min_u = pu
            if pu > max_u: max_u = pu
            if pv < min_v: min_v = pv
            if pv > max_v: max_v = pv
        w = max_u - min_u
        h = max_v - min_v
        area = w * h
        if best is None or area < best["area"]:
            corners = [
                (min_u * ux + min_v * vx, min_u * uy + min_v * vy),
                (max_u * ux + min_v * vx, max_u * uy + min_v * vy),
                (max_u * ux + max_v * vx, max_u * uy + max_v * vy),
                (min_u * ux + max_v * vx, min_u * uy + max_v * vy),
            ]
            best = {"area": area, "width": w, "height": h, "corners": corners, "hull": hull}
    if best is None:
        x, y = hull[0]
        return {"area": 0.0, "width": 0.0, "height": 0.0, "corners": [(x, y)] * 4, "hull": hull}
    return best
