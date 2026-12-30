import math


def superformula_radius(phi, m=6.0, n1=1.0, n2=1.0, n3=1.0, a=1.0, b=1.0):
    if any(isinstance(v, bool) or not math.isfinite(v) for v in (phi, m, n1, n2, n3, a, b)):
        raise ValueError("All parameters must be finite numbers")
    if a <= 0.0 or b <= 0.0 or n1 == 0.0:
        raise ValueError("a, b must be > 0 and n1 must be non-zero")
    c = abs(math.cos(m * phi / 4.0) / a)
    s_sin = abs(math.sin(m * phi / 4.0) / b)
    if (c <= 1e-12 and n2 < 0.0) or (s_sin <= 1e-12 and n3 < 0.0):
        return 0.0
    try:
        t1 = c ** n2
        t2 = s_sin ** n3
        s = t1 + t2
        if s <= 1e-18 or not math.isfinite(s):
            return 0.0
        r = s ** (-1.0 / n1)
    except (OverflowError, ZeroDivisionError):
        return 0.0
    return r if math.isfinite(r) else 0.0


def sample_curve(m=6.0, n1=1.0, n2=1.0, n3=1.0, a=1.0, b=1.0, steps=360):
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 8:
        raise ValueError("steps must be an integer >= 8")
    pts = []
    for i in range(steps + 1):
        phi = 2.0 * math.pi * i / steps
        r = superformula_radius(phi, m, n1, n2, n3, a, b)
        pts.append((r * math.cos(phi), r * math.sin(phi)))
    return pts


def export_svg(pts, scale=120.0):
    if isinstance(scale, bool) or not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("scale must be a positive finite number")
    coords = " ".join(f"{150 + x * scale:.2f},{150 - y * scale:.2f}" for x, y in pts)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300"><polyline fill="none" stroke="#38bdf8" stroke-width="2" points="{coords}"/></svg>'
