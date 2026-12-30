import math

def superformula_radius(phi, m=6.0, n1=0.5, n2=1.7, n3=1.7, a=1.0, b=1.0):
    for v in (phi, m, n1, n2, n3, a, b):
        if not math.isfinite(v):
            raise ValueError("All superformula parameters must be finite")
    if a <= 0 or b <= 0 or n1 == 0:
        raise ValueError("a, b must be > 0 and n1 != 0")
    t1 = abs(math.cos(m * phi / 4.0) / a) ** n2
    t2 = abs(math.sin(m * phi / 4.0) / b) ** n3
    s = t1 + t2
    if s <= 1e-18:
        return 0.0
    return s ** (-1.0 / n1)

def sample_superformula(m=6.0, n1=0.5, n2=1.7, n3=1.7, a=1.0, b=1.0, steps=360):
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 8:
        raise ValueError("steps must be integer >= 8")
    pts = []
    for i in range(steps):
        phi = 2.0 * math.pi * i / steps
        r = superformula_radius(phi, m, n1, n2, n3, a, b)
        pts.append((r * math.cos(phi), r * math.sin(phi)))
    return pts

def export_svg(m=6.0, n1=0.5, n2=1.7, n3=1.7, a=1.0, b=1.0, steps=360, scale=120.0):
    pts = sample_superformula(m, n1, n2, n3, a, b, steps)
    d = "M " + " L ".join(f"{x * scale:.2f} {y * scale:.2f}" for x, y in pts) + " Z"
    rad = max((math.hypot(x, y) for x, y in pts), default=1.0) * scale + 20.0
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-rad:.1f} {-rad:.1f} {2*rad:.1f} {2*rad:.1f}"><rect x="{-rad:.1f}" y="{-rad:.1f}" width="{2*rad:.1f}" height="{2*rad:.1f}" fill="#0f172a"/><path d="{d}" fill="rgba(56,189,248,0.22)" stroke="#38bdf8" stroke-width="2.2"/></svg>'
