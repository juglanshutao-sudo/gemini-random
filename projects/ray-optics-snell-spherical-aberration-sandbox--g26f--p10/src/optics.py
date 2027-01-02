"""Exact 2D geometric ray optics engine: Snell's law, TIR, and biconvex spherical lens aberration."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Vec2:
    x: float
    y: float

    def __add__(self, o: "Vec2") -> "Vec2":
        return Vec2(self.x + o.x, self.y + o.y)

    def __sub__(self, o: "Vec2") -> "Vec2":
        return Vec2(self.x - o.x, self.y - o.y)

    def __mul__(self, s: float) -> "Vec2":
        return Vec2(self.x * s, self.y * s)

    def dot(self, o: "Vec2") -> float:
        return self.x * o.x + self.y * o.y

    def norm(self) -> float:
        return math.hypot(self.x, self.y)

    def normalized(self) -> "Vec2":
        n = self.norm()
        return Vec2(self.x / n, self.y / n) if n > 0 else Vec2(1.0, 0.0)


def refract_or_reflect(d: Vec2, normal: Vec2, n1: float, n2: float) -> Tuple[Vec2, bool]:
    """Vector Snell's law. Returns (new_dir, is_tir). Normal points against incoming ray."""
    d = d.normalized()
    n = normal.normalized()
    if d.dot(n) > 0:
        n = Vec2(-n.x, -n.y)
    cos_i = -d.dot(n)
    eta = n1 / n2
    sin2_t = eta * eta * max(0.0, 1.0 - cos_i * cos_i)
    if sin2_t > 1.0:
        # Total internal reflection
        refl = d + n * (2.0 * cos_i)
        return refl.normalized(), True
    cos_t = math.sqrt(max(0.0, 1.0 - sin2_t))
    refr = d * eta + n * (eta * cos_i - cos_t)
    return refr.normalized(), False


def intersect_circle(orig: Vec2, d: Vec2, center: Vec2, radius: float, eps: float = 1e-9) -> List[float]:
    oc = orig - center
    b = 2.0 * oc.dot(d)
    c = oc.dot(oc) - radius * radius
    disc = b * b - 4.0 * c
    if disc < 0:
        return []
    sq = math.sqrt(disc)
    ts = [(-b - sq) / 2.0, (-b + sq) / 2.0]
    return sorted(t for t in ts if t > eps)


@dataclass
class BiconvexLens:
    center_x: float
    radius: float
    thickness: float
    aperture: float
    n_glass: float

    def __post_init__(self) -> None:
        if self.radius <= 0 or self.aperture <= 0 or self.aperture >= self.radius:
            raise ValueError('Require 0 < aperture < radius')
        sag = self.radius - math.sqrt(self.radius ** 2 - self.aperture ** 2)
        if self.thickness < 2.0 * sag:
            raise ValueError(f'Crossed lens surfaces: thickness {self.thickness} < 2*sag {2*sag:.2f}')

    @property
    def left_circle_center(self) -> Vec2:
        # Front surface bows left; center is to the right of lens center
        return Vec2(self.center_x - self.thickness / 2.0 + self.radius, 0.0)

    @property
    def right_circle_center(self) -> Vec2:
        # Back surface bows right; center is to the left of lens center
        return Vec2(self.center_x + self.thickness / 2.0 - self.radius, 0.0)


def trace_ray_through_lens(y0: float, lens: BiconvexLens, x_start: float = -300.0, x_end: float = 450.0) -> Tuple[List[Vec2], Optional[float], bool]:
    """Trace a horizontal ray at height y0 through a symmetric biconvex spherical lens.
    Returns (polyline_points, x_axis_crossing, had_tir).
    """
    pts = [Vec2(x_start, y0)]
    orig = Vec2(x_start, y0)
    d = Vec2(1.0, 0.0)

    # 1. Intersect left surface (front face, x < center_x)
    c_left = lens.left_circle_center
    ts_l = intersect_circle(orig, d, c_left, lens.radius)
    hit1 = None
    for t in ts_l:
        p = orig + d * t
        if p.x <= lens.center_x and abs(p.y) <= lens.aperture:
            hit1 = p
            break
    if hit1 is None:
        pts.append(Vec2(x_end, y0))
        return pts, None, False

    pts.append(hit1)
    n1_vec = (hit1 - c_left).normalized()
    d1, tir1 = refract_or_reflect(d, n1_vec, 1.0, lens.n_glass)
    if tir1:
        pts.append(hit1 + d1 * 200.0)
        return pts, None, True

    # 2. Intersect right surface (back face, x >= center_x - thickness)
    c_right = lens.right_circle_center
    ts_r = intersect_circle(hit1, d1, c_right, lens.radius)
    hit2 = None
    for t in ts_r:
        p = hit1 + d1 * t
        if p.x >= hit1.x - 1e-6 and abs(p.y) <= lens.aperture * 1.15:
            hit2 = p
            break
    if hit2 is None:
        pts.append(hit1 + d1 * 300.0)
        return pts, None, False

    pts.append(hit2)
    n2_vec = (hit2 - c_right).normalized()
    d2, tir2 = refract_or_reflect(d1, n2_vec, lens.n_glass, 1.0)
    if tir2:
        pts.append(hit2 + d2 * 200.0)
        return pts, None, True

    # Compute optical axis crossing (y = 0)
    x_focus = None
    if abs(d2.y) > 1e-12:
        t_axis = -hit2.y / d2.y
        if t_axis > 0:
            x_focus = hit2.x + t_axis * d2.x

    # Extend to x_end
    if abs(d2.x) > 1e-9:
        t_end = (x_end - hit2.x) / d2.x
        if t_end > 0:
            pts.append(hit2 + d2 * t_end)
        else:
            pts.append(hit2 + d2 * 300.0)
    else:
        pts.append(hit2 + d2 * 300.0)
    return pts, x_focus, False


def compute_longitudinal_spherical_aberration(lens: BiconvexLens) -> Tuple[float, float, float]:
    """Return (paraxial_focus_x, marginal_focus_x, lsa = paraxial - marginal)."""
    _, x_par, _ = trace_ray_through_lens(1.0, lens)
    _, x_mar, _ = trace_ray_through_lens(lens.aperture * 0.85, lens)
    if abs(lens.n_glass - 1.0) < 1e-9:
        raise ValueError('No refraction when n_glass == 1.0 (parallel rays never focus)')
    if x_par is None or x_mar is None:
        raise ValueError('Ray missed lens or experienced TIR')
    return x_par, x_mar, x_par - x_mar
