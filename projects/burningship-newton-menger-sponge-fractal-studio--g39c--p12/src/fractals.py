"""Burning Ship, Cubic Newton Basin & Menger Sponge SVG Generator (V2 hardened)."""
from __future__ import annotations
import math


def _chk_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        raise ValueError(f"{name} must be finite real")
    return float(val)


def _chk_pos_int(val: int, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val < 1:
        raise ValueError(f"{name} must be int >= 1")
    return int(val)


def burning_ship_escape(cx: float, cy: float, max_iter: int = 80) -> float:
    cx = _chk_finite(cx, "cx")
    cy = _chk_finite(cy, "cy")
    max_iter = _chk_pos_int(max_iter, "max_iter")
    x, y = 0.0, 0.0
    for i in range(max_iter):
        x2, y2 = x * x, y * y
        if x2 + y2 > 4.0:
            return float(i)
        y = abs(2.0 * x * y) + cy
        x = x2 - y2 + cx
    return float(max_iter)


def newton_cubic_basin(x: float, y: float, max_iter: int = 40, tol: float = 1e-6) -> tuple[int, int]:
    """Classify (x, y) into one of the 3 roots of z^3 - 1 = 0 without z**3 overflow (R5 P0 fix)."""
    x = _chk_finite(x, "x")
    y = _chk_finite(y, "y")
    max_iter = _chk_pos_int(max_iter, "max_iter")
    tol = _chk_finite(tol, "tol")
    if tol <= 0.0:
        raise ValueError("tol must be > 0")
    roots = [
        complex(1.0, 0.0),
        complex(-0.5, math.sqrt(3.0) / 2.0),
        complex(-0.5, -math.sqrt(3.0) / 2.0),
    ]
    z = complex(x, y)
    for it in range(max_iter):
        for idx, r in enumerate(roots):
            if abs(z - r) < tol:
                return idx, it
        az = abs(z)
        if az < 1e-12:
            return -1, it
        if az > 1e100:
            # For huge |z|, z - (z^3 - 1)/(3z^2) == (2/3) * z (overflow-safe)
            z = (2.0 / 3.0) * z
        else:
            z = (2.0 * z + 1.0 / (z * z)) / 3.0
    return -1, max_iter


def menger_sponge_svg(depth: int = 2, size: float = 270.0) -> str:
    if isinstance(depth, bool) or not isinstance(depth, int) or not (0 <= depth <= 5):
        raise ValueError("depth must be int in [0, 5]")
    size = _chk_finite(size, "size")
    if size <= 0.0:
        raise ValueError("size must be > 0")
    holes: list[str] = []

    def carve(x: float, y: float, s: float, d: int):
        if d == 0:
            return
        ns = s / 3.0
        holes.append(f'<rect x="{x + ns:.2f}" y="{y + ns:.2f}" width="{ns:.2f}" height="{ns:.2f}" fill="#0f172a"/>')
        for r in range(3):
            for c in range(3):
                if r == 1 and c == 1:
                    continue
                carve(x + c * ns, y + r * ns, ns, d - 1)

    carve(0.0, 0.0, size, depth)
    body = "".join(holes)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size:.0f}" height="{size:.0f}" viewBox="0 0 {size:.0f} {size:.0f}"><rect width="{size:.0f}" height="{size:.0f}" fill="#38bdf8"/>{body}</svg>'
