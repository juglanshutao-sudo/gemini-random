import math
import numpy as np


def cantor_dust_squares(depth: int) -> list[tuple[float, float, float]]:
    if depth < 0 or depth > 6:
        raise ValueError("depth must be in [0, 6]")
    squares = [(0.0, 0.0, 1.0)]
    for _ in range(depth):
        nxt = []
        for x, y, s in squares:
            ns = s / 3.0
            for dx in (0.0, 2.0 * ns):
                for dy in (0.0, 2.0 * ns):
                    nxt.append((x + dx, y + dy, ns))
        squares = nxt
    return squares


def cantor_dust_hausdorff_dim() -> float:
    return math.log(4.0) / math.log(3.0)


def smooth_escape_grid(width: int = 80, height: int = 60, max_iter: int = 64, mode: str = "mandelbrot", julia_c: complex = complex(-0.7, 0.27015)) -> np.ndarray:
    if width <= 0 or height <= 0 or max_iter <= 0:
        raise ValueError("width, height, max_iter must be > 0")
    if not (math.isfinite(julia_c.real) and math.isfinite(julia_c.imag)):
        raise ValueError("julia_c must be finite")
    xs = np.linspace(-2.0, 1.0 if mode == "mandelbrot" else 2.0, width)
    ys = np.linspace(-1.3, 1.3, height)
    X, Y = np.meshgrid(xs, ys)
    if mode == "mandelbrot":
        C = X + 1j * Y
        Z = np.zeros_like(C)
    elif mode == "julia":
        Z = X + 1j * Y
        C = np.full_like(Z, julia_c)
    else:
        raise ValueError("mode must be 'mandelbrot' or 'julia'")
    smooth = np.zeros(Z.shape, dtype=np.float64)
    active = np.ones(Z.shape, dtype=bool)
    for k in range(max_iter):
        Z[active] = Z[active] ** 2 + C[active]
        mag = np.abs(Z)
        escaped = active & (mag > 16.0)
        if np.any(escaped):
            val = k + 1.0 - np.log2(np.log2(np.maximum(mag[escaped], 16.0)))
            smooth[escaped] = np.maximum(val, 0.0)
            active[escaped] = False
        if not np.any(active):
            break
    return smooth


def export_cantor_svg(depth: int = 3, size: int = 400) -> str:
    if size <= 0:
        raise ValueError("size must be > 0")
    sq = cantor_dust_squares(depth)
    rects = "".join(
        f'<rect x="{x*size:.2f}" y="{y*size:.2f}" width="{s*size:.2f}" height="{s*size:.2f}" fill="#38bdf8"/>'
        for x, y, s in sq
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">{rects}</svg>'
