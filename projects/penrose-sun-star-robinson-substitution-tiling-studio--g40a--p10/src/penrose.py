import cmath
import math

PHI = (1.0 + math.sqrt(5.0)) / 2.0


def initial_wheel(mode="sun", radius=240.0):
    if mode not in ("sun", "star"):
        raise ValueError("mode must be 'sun' or 'star'")
    if isinstance(radius, bool) or not math.isfinite(radius) or radius <= 0.0:
        raise ValueError("radius must be positive finite")
    tris = []
    for i in range(10):
        b = cmath.rect(radius, (2 * i - 1) * math.pi / 10.0)
        c = cmath.rect(radius, (2 * i + 1) * math.pi / 10.0)
        if i % 2 == 0:
            b, c = c, b
        tris.append((0 if mode == "sun" else 1, 0j, b, c))
    return tris


def subdivide(tris):
    out = []
    for color, a, b, c in tris:
        if color == 0:
            p = a + (b - a) / PHI
            out.append((0, c, p, b))
            out.append((1, p, c, a))
        else:
            q = b + (a - b) / PHI
            r = b + (c - b) / PHI
            out.append((1, r, c, a))
            out.append((1, q, r, b))
            out.append((0, r, q, a))
    return out


def generate_penrose(generations=4, mode="sun", radius=240.0):
    if isinstance(generations, bool) or not isinstance(generations, int) or generations < 0 or generations > 7:
        raise ValueError("generations must be integer in [0, 7]")
    tris = initial_wheel(mode=mode, radius=radius)
    for _ in range(generations):
        tris = subdivide(tris)
    return tris


def penrose_svg(generations=4, mode="sun", radius=240.0):
    if isinstance(radius, bool) or not math.isfinite(radius) or radius < 1.0 or not math.isfinite(radius * 2.2):
        raise ValueError("radius must be finite and >= 1.0 without SVG overflow")
    tris = generate_penrose(generations=generations, mode=mode, radius=radius)
    size = radius * 2.2
    cx = size / 2.0
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size:.1f}" height="{size:.1f}" viewBox="0 0 {size:.1f} {size:.1f}">']
    for color, a, b, c in tris:
        fill = "#1f6feb" if color == 0 else "#f59e0b"
        pts = f"{cx + a.real:.2f},{cx + a.imag:.2f} {cx + b.real:.2f},{cx + b.imag:.2f} {cx + c.real:.2f},{cx + c.imag:.2f}"
        lines.append(f'<polygon points="{pts}" fill="{fill}" stroke="#0d1117" stroke-width="0.6"/>')
    lines.append("</svg>")
    return "\n".join(lines)
