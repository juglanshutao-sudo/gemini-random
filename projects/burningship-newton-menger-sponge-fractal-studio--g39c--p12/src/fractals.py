import math
import numpy as np


def burning_ship_escape(cx: float, cy: float, max_iter: int = 80) -> float:
    """Smooth escape count for the Burning Ship fractal z_{n+1} = (|Re z| + i|Im z|)^2 + c."""
    if max_iter < 1:
        raise ValueError("max_iter must be >= 1")
    zx, zy = 0.0, 0.0
    for i in range(max_iter):
        ax, ay = abs(zx), abs(zy)
        nx = ax * ax - ay * ay + cx
        ny = 2.0 * ax * ay + cy
        zx, zy = nx, ny
        r2 = zx * zx + zy * zy
        if r2 > 16.0:
            nu = i + 1.0 - math.log2(max(1.0, math.log2(r2) * 0.5))
            return max(0.0, nu)
    return float(max_iter)


def newton_cubic_basin(x: float, y: float, max_iter: int = 40, tol: float = 1e-6) -> tuple[int, int]:
    """Newton-Raphson root basin for z^3 - 1 = 0 returning (root_index 0..2 or -1, iterations)."""
    roots = [1.0 + 0.0j, complex(-0.5, math.sqrt(3) / 2.0), complex(-0.5, -math.sqrt(3) / 2.0)]
    z = complex(x, y)
    for it in range(max_iter):
        if abs(z) < 1e-12:
            return -1, it
        z = z - (z ** 3 - 1.0) / (3.0 * z * z)
        for ri, r in enumerate(roots):
            if abs(z - r) < tol:
                return ri, it + 1
    return -1, max_iter


def menger_slice_svg(depth: int = 3, size: float = 360.0) -> str:
    """Generate 2D Menger Sponge cross-section SVG with validated dimensions."""
    if depth < 0 or depth > 5 or size <= 0:
        raise ValueError("depth must be in [0, 5] and size > 0")
    holes = []

    def carve(x: float, y: float, s: float, d: int):
        if d == 0:
            return
        t = s / 3.0
        holes.append((x + t, y + t, t))
        for r in range(3):
            for c in range(3):
                if r == 1 and c == 1:
                    continue
                carve(x + c * t, y + r * t, t, d - 1)

    carve(0.0, 0.0, size, depth)
    rects = "".join(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{w:.2f}" fill="#0f172a"/>' for x, y, w in holes)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size:.0f}" height="{size:.0f}"><rect width="{size:.0f}" height="{size:.0f}" fill="#38bdf8"/>{rects}</svg>'
