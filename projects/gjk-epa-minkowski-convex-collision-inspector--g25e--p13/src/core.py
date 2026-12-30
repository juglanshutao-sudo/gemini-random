"""2D GJK (Gilbert-Johnson-Keerthi) collision detection + EPA (Expanding Polytope Algorithm) MTV solver."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

Vec2 = Tuple[float, float]


def sub(a: Vec2, b: Vec2) -> Vec2:
    return (a[0] - b[0], a[1] - b[1])


def neg(a: Vec2) -> Vec2:
    return (-a[0], -a[1])


def dot(a: Vec2, b: Vec2) -> float:
    return a[0] * b[0] + a[1] * b[1]


def cross_z(a: Vec2, b: Vec2) -> float:
    return a[0] * b[1] - a[1] * b[0]


def triple_product(a: Vec2, b: Vec2, c: Vec2) -> Vec2:
    """Compute (a x b) x c = b*(a.c) - a*(b.c)."""
    ac = dot(a, c)
    bc = dot(b, c)
    return (b[0] * ac - a[0] * bc, b[1] * ac - a[1] * bc)


def support_point(poly: List[Vec2], direction: Vec2) -> Vec2:
    return max(poly, key=lambda p: dot(p, direction))


def minkowski_support(poly_a: List[Vec2], poly_b: List[Vec2], direction: Vec2) -> Vec2:
    return sub(support_point(poly_a, direction), support_point(poly_b, neg(direction)))


def minkowski_difference_hull(poly_a: List[Vec2], poly_b: List[Vec2]) -> List[Vec2]:
    """Compute convex hull (Andrew's monotone chain) of A - B."""
    pts = sorted({(round(a[0] - b[0], 9), round(a[1] - b[1], 9)) for a in poly_a for b in poly_b})
    if len(pts) <= 2:
        return pts

    def cross(o: Vec2, a: Vec2, b: Vec2) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: List[Vec2] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: List[Vec2] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


@dataclass
class CollisionResult:
    colliding: bool
    simplex: List[Vec2]
    mtv_normal: Optional[Vec2] = None
    penetration_depth: float = 0.0
    distance: float = 0.0


def gjk_intersect(poly_a: List[Vec2], poly_b: List[Vec2], max_iter: int = 64) -> Tuple[bool, List[Vec2]]:
    """Run 2D GJK to determine if two convex polygons intersect."""
    ca = (sum(p[0] for p in poly_a) / len(poly_a), sum(p[1] for p in poly_a) / len(poly_a))
    cb = (sum(p[0] for p in poly_b) / len(poly_b), sum(p[1] for p in poly_b) / len(poly_b))
    d = sub(cb, ca)
    if abs(d[0]) < 1e-12 and abs(d[1]) < 1e-12:
        d = (1.0, 0.0)

    simplex: List[Vec2] = [minkowski_support(poly_a, poly_b, d)]
    d = neg(simplex[0])

    for _ in range(max_iter):
        if abs(d[0]) < 1e-12 and abs(d[1]) < 1e-12:
            return True, simplex
        a = minkowski_support(poly_a, poly_b, d)
        if dot(a, d) < -1e-12:
            return False, simplex
        simplex.append(a)
        if _handle_simplex(simplex, d_box := [d]):
            return True, simplex
        d = d_box[0]
    return False, simplex


def _handle_simplex(simplex: List[Vec2], d_box: List[Vec2]) -> bool:
    if len(simplex) == 2:
        b, a = simplex[0], simplex[1]
        ab = sub(b, a)
        ao = neg(a)
        perp = triple_product(ab, ao, ab)
        if abs(perp[0]) < 1e-12 and abs(perp[1]) < 1e-12:
            # Origin lies on segment AB if dot(a, b) <= 0
            if dot(a, b) <= 1e-12:
                return True
            perp = (-ab[1], ab[0])
        d_box[0] = perp
        return False

    c, b, a = simplex[0], simplex[1], simplex[2]
    ab = sub(b, a)
    ac = sub(c, a)
    ao = neg(a)
    ab_perp = triple_product(ac, ab, ab)
    ac_perp = triple_product(ab, ac, ac)

    if dot(ab_perp, ao) > 0:
        simplex.pop(0)  # remove c
        d_box[0] = ab_perp
        return False
    if dot(ac_perp, ao) > 0:
        simplex.pop(1)  # remove b
        d_box[0] = ac_perp
        return False
    return True


def epa_mtv(poly_a: List[Vec2], poly_b: List[Vec2], simplex: List[Vec2], max_iter: int = 64) -> Tuple[Vec2, float]:
    """Compute Minimum Translation Vector (normal, depth) via Expanding Polytope Algorithm."""
    polytope = list(simplex)
    # Ensure we have a 3-vertex simplex with non-zero area before EPA
    if len(polytope) < 3:
        for d in ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)):
            p = minkowski_support(poly_a, poly_b, d)
            if p not in polytope:
                polytope.append(p)
            if len(polytope) == 3:
                break

    # Ensure counter-clockwise winding
    if len(polytope) >= 3 and cross_z(sub(polytope[1], polytope[0]), sub(polytope[2], polytope[0])) < 0:
        polytope[1], polytope[2] = polytope[2], polytope[1]

    best_normal = (1.0, 0.0)
    best_dist = float("inf")

    for _ in range(max_iter):
        best_idx = 0
        best_dist = float("inf")
        n = len(polytope)
        for i in range(n):
            a = polytope[i]
            b = polytope[(i + 1) % n]
            e = sub(b, a)
            # Outward normal for CCW polygon is (e.y, -e.x)
            norm_raw = (e[1], -e[0])
            length = math.hypot(norm_raw[0], norm_raw[1])
            if length < 1e-12:
                continue
            normal = (norm_raw[0] / length, norm_raw[1] / length)
            dist = dot(normal, a)
            if dist < best_dist:
                best_dist = dist
                best_normal = normal
                best_idx = (i + 1) % n

        sup = minkowski_support(poly_a, poly_b, best_normal)
        sup_dist = dot(sup, best_normal)
        if sup_dist - best_dist < 1e-6 or any(math.hypot(sup[0] - v[0], sup[1] - v[1]) < 1e-9 for v in polytope):
            return best_normal, max(best_dist, 0.0)
        polytope.insert(best_idx, sup)

    return best_normal, max(best_dist, 0.0)


def point_to_segment_dist(p: Vec2, a: Vec2, b: Vec2) -> float:
    ab = sub(b, a)
    denom = dot(ab, ab)
    if denom < 1e-12:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / denom))
    proj = (a[0] + t * ab[0], a[1] + t * ab[1])
    return math.hypot(p[0] - proj[0], p[1] - proj[1])


def inspect_collision(poly_a: List[Vec2], poly_b: List[Vec2]) -> CollisionResult:
    hit, simplex = gjk_intersect(poly_a, poly_b)
    if hit:
        normal, depth = epa_mtv(poly_a, poly_b, simplex)
        return CollisionResult(True, simplex, mtv_normal=normal, penetration_depth=depth, distance=0.0)
    hull = minkowski_difference_hull(poly_a, poly_b)
    min_d = float("inf")
    for i in range(len(hull)):
        min_d = min(min_d, point_to_segment_dist((0.0, 0.0), hull[i], hull[(i + 1) % len(hull)]))
    return CollisionResult(False, simplex, distance=min_d)
