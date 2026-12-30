"""Sutherland-Hodgman 2D Polygon Clipping against a Convex Clip Polygon."""

def signed_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    if n < 3:
        return 0.0
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))

def _cross(a, b, p) -> float:
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

def _intersect(s, e, cp1, cp2) -> tuple[float, float]:
    dc = (cp1[0] - cp2[0], cp1[1] - cp2[1])
    dp = (s[0] - e[0], s[1] - e[1])
    n1 = cp1[0] * cp2[1] - cp1[1] * cp2[0]
    n2 = s[0] * e[1] - s[1] * e[0]
    denom = dc[0] * dp[1] - dc[1] * dp[0]
    if abs(denom) < 1e-12:
        return e
    return ((n1 * dp[0] - n2 * dc[0]) / denom, (n1 * dp[1] - n2 * dc[1]) / denom)

def clip_polygon(subject: list[tuple[float, float]], clip: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if len(subject) < 3 or len(clip) < 3:
        return []
    clip_ccw = list(clip) if signed_area(clip) >= 0 else list(reversed(clip))
    output = list(subject)
    for i in range(len(clip_ccw)):
        cp1 = clip_ccw[i]
        cp2 = clip_ccw[(i + 1) % len(clip_ccw)]
        inp = output
        output = []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            e_in = _cross(cp1, cp2, e) >= -1e-9
            s_in = _cross(cp1, cp2, s) >= -1e-9
            if e_in:
                if not s_in:
                    output.append(_intersect(s, e, cp1, cp2))
                output.append(e)
            elif s_in:
                output.append(_intersect(s, e, cp1, cp2))
            s = e
    return output
