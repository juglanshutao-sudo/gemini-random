"""Marching Squares isocontour extractor with linear edge interpolation and saddle disambiguation."""

from dataclasses import dataclass
from typing import List, Tuple
import numpy as np


@dataclass
class Metaball:
    x: float
    y: float
    r: float


def metaball_field(balls: List[Metaball], xs: np.ndarray, ys: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    XX, YY = np.meshgrid(xs, ys)
    field = np.zeros_like(XX, dtype=np.float64)
    for b in balls:
        field += (b.r * b.r) / ((XX - b.x) ** 2 + (YY - b.y) ** 2 + eps)
    return field


def _interp(p1: Tuple[float, float], p2: Tuple[float, float], v1: float, v2: float, iso: float) -> Tuple[float, float]:
    denom = v2 - v1
    t = 0.5 if abs(denom) < 1e-12 else max(0.0, min(1.0, (iso - v1) / denom))
    return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))


def extract_isocontours(
    field: np.ndarray,
    xs: np.ndarray,
    ys: np.ndarray,
    iso: float = 1.0,
) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Extract line segments using 16-case Marching Squares with asymptotic decider on saddles (5, 10)."""
    ny, nx = field.shape
    if (ny, nx) != (len(ys), len(xs)):
        raise ValueError(f'field.shape {field.shape} != ({len(ys)}, {len(xs)})')
    segments: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []

    for j in range(ny - 1):
        for i in range(nx - 1):
            # Corners: bl (0), br (1), tr (2), tl (3)
            v0 = float(field[j, i])
            v1 = float(field[j, i + 1])
            v2 = float(field[j + 1, i + 1])
            v3 = float(field[j + 1, i])

            idx = (1 if v0 >= iso else 0) | (2 if v1 >= iso else 0) | (4 if v2 >= iso else 0) | (8 if v3 >= iso else 0)
            if idx == 0 or idx == 15:
                continue

            p0 = (float(xs[i]), float(ys[j]))
            p1 = (float(xs[i + 1]), float(ys[j]))
            p2 = (float(xs[i + 1]), float(ys[j + 1]))
            p3 = (float(xs[i]), float(ys[j + 1]))

            # Edge mid-interpolations: bottom(0), right(1), top(2), left(3)
            e0 = _interp(p0, p1, v0, v1, iso)
            e1 = _interp(p1, p2, v1, v2, iso)
            e2 = _interp(p3, p2, v3, v2, iso)
            e3 = _interp(p0, p3, v0, v3, iso)

            if idx in (5, 10):
                # Asymptotic decider (Nielson & Hamann 1991): bilinear saddle value
                denom = (v0 + v2) - (v1 + v3)
                saddle_val = (v0 * v2 - v1 * v3) / denom if abs(denom) > 1e-12 else 0.25 * (v0 + v1 + v2 + v3)
                if idx == 5:
                    if saddle_val >= iso:
                        segments.extend([(e3, e2), (e0, e1)])
                    else:
                        segments.extend([(e3, e0), (e1, e2)])
                else:
                    if saddle_val >= iso:
                        segments.extend([(e3, e0), (e1, e2)])
                    else:
                        segments.extend([(e3, e2), (e0, e1)])
                continue

            table = {
                1: [(e3, e0)], 14: [(e3, e0)],
                2: [(e0, e1)], 13: [(e0, e1)],
                3: [(e3, e1)], 12: [(e3, e1)],
                4: [(e1, e2)], 11: [(e1, e2)],
                6: [(e0, e2)], 9: [(e0, e2)],
                7: [(e3, e2)], 8: [(e3, e2)],
            }
            segments.extend(table[idx])
    return segments
