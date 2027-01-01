"""Halftone dithering (4x4 Ordered Bayer, Floyd-Steinberg Error Diffusion) and Weighted Lloyd Stippling."""

from __future__ import annotations
import math
import random

BAYER_4X4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def _validate_img(img: list[list[float]]) -> tuple[int, int]:
    if not img or not img[0]:
        raise ValueError("Image must be non-empty 2D float array in [0, 1].")
    h, w = len(img), len(img[0])
    for row in img:
        if len(row) != w:
            raise ValueError("Image rows must have uniform width.")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not (0.0 <= float(v) <= 1.0):
                raise ValueError("Image pixel intensities must be finite numbers in [0.0, 1.0].")
    return h, w


def ordered_bayer_dither(img: list[list[float]]) -> list[list[int]]:
    h, w = _validate_img(img)
    out = [[0] * w for _ in range(h)]
    for r in range(h):
        for c in range(w):
            thresh = (BAYER_4X4[r & 3][c & 3] + 0.5) / 16.0
            out[r][c] = 1 if img[r][c] >= thresh else 0
    return out


def floyd_steinberg_dither(img: list[list[float]]) -> list[list[int]]:
    h, w = _validate_img(img)
    buf = [[float(v) for v in row] for row in img]
    out = [[0] * w for _ in range(h)]
    for r in range(h):
        for c in range(w):
            old = buf[r][c]
            new = 1.0 if old >= 0.5 else 0.0
            out[r][c] = int(new)
            err = old - new
            if c + 1 < w:
                buf[r][c + 1] += err * (7.0 / 16.0)
            if r + 1 < h:
                if c > 0:
                    buf[r + 1][c - 1] += err * (3.0 / 16.0)
                buf[r + 1][c] += err * (5.0 / 16.0)
                if c + 1 < w:
                    buf[r + 1][c + 1] += err * (1.0 / 16.0)
    return out


def weighted_lloyd_stipple(img: list[list[float]], n_points: int = 40, iters: int = 5, seed: int = 7) -> list[tuple[float, float]]:
    """Density-weighted Lloyd Voronoi relaxation concentrating stipples in dark (1 - intensity) regions."""
    h, w = _validate_img(img)
    if isinstance(n_points, bool) or isinstance(iters, bool) or n_points <= 0 or iters < 0:
        raise ValueError("n_points must be > 0 and iters >= 0.")
    rng = random.Random(seed)
    pts = [(rng.uniform(0.0, w - 1e-6), rng.uniform(0.0, h - 1e-6)) for _ in range(n_points)]
    for _ in range(iters):
        sx = [0.0] * n_points
        sy = [0.0] * n_points
        sw = [0.0] * n_points
        for r in range(h):
            for c in range(w):
                weight = max(1e-4, 1.0 - max(0.0, min(1.0, img[r][c])))
                best_i = 0
                best_d = 1e30
                for idx, (px, py) in enumerate(pts):
                    d = (c + 0.5 - px) ** 2 + (r + 0.5 - py) ** 2
                    if d < best_d:
                        best_d = d
                        best_i = idx
                sx[best_i] += (c + 0.5) * weight
                sy[best_i] += (r + 0.5) * weight
                sw[best_i] += weight
        pts = [
            (sx[i] / sw[i], sy[i] / sw[i]) if sw[i] > 0 else pts[i]
            for i in range(n_points)
        ]
    return pts
