"""Sutherland-Hodgman Reentrant Polygon Clipping V2 with Convexity Guard & Degenerate Normalization."""

def signed_area(poly: list[tuple[float, float]]) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))

def is_convex(poly: list[tuple[float, float]], eps: float = 1e-10) -> bool:
    n = len(poly)
    if n < 3 or abs(signed_area(poly)) < eps:
        return False
    sign = 0
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) > eps:
            cur = 1 if cross > 0 else -1
            if sign == 0:
                sign = cur
            elif cur != sign:
                return False
    return sign != 0

def _dedup_poly(poly: list[tuple[float, float]], eps: float = 1e-9) -> list[tuple[float, float]]:
    if not poly:
        return []
    out = [poly[0]]
    for pt in poly[1:]:
        if abs(pt[0] - out[-1][0]) > eps or abs(pt[1] - out[-1][1]) > eps:
            out.append(pt)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) <= eps and abs(out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out

def _inside(p, a, b, orient: float) -> bool:
    return ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) * orient >= -1e-12

def _intersect(s, e, a, b):
    dc = (a[0] - b[0], a[1] - b[1])
    dp = (s[0] - e[0], s[1] - e[1])
    denom = dc[0] * dp[1] - dc[1] * dp[0]
    if abs(denom) < 1e-12:
        return ((s[0] + e[0]) * 0.5, (s[1] + e[1]) * 0.5)
    n1 = a[0] * b[1] - a[1] * b[0]
    n2 = s[0] * e[1] - s[1] * e[0]
    return ((n1 * dp[0] - n2 * dc[0]) / denom, (n1 * dp[1] - n2 * dc[1]) / denom)

def clip_polygon(subject: list[tuple[float, float]], clip: list[tuple[float, float]], eps: float = 1e-9) -> list[tuple[float, float]]:
    if not is_convex(clip, eps=eps):
        raise ValueError("Sutherland-Hodgman requires a non-degenerate convex clip polygon")
    if len(subject) < 3:
        return []
    orient = 1.0 if signed_area(clip) > 0 else -1.0
    output = list(subject)
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp = output
        output = []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            if _inside(e, a, b, orient):
                if not _inside(s, a, b, orient):
                    output.append(_intersect(s, e, a, b))
                output.append(e)
            elif _inside(s, a, b, orient):
                output.append(_intersect(s, e, a, b))
            s = e
    output = _dedup_poly(output, eps=eps)
    if len(output) < 3 or abs(signed_area(output)) < eps:
        return []
    return output
