"""Apollonian Gasket Generator V2 via Complex Descartes Circle Theorem (fixes symmetric root drop!)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import cmath
import math


@dataclass(frozen=True)
class Circle:
    k: float
    z: complex

    @property
    def radius(self) -> float:
        return abs(1.0 / self.k)


def descartes_curvatures(k1: float, k2: float, k3: float) -> Tuple[float, float]:
    s = k1 + k2 + k3
    disc = max(0.0, k1 * k2 + k2 * k3 + k3 * k1)
    r = 2.0 * math.sqrt(disc)
    return s + r, s - r


def _tangency_residual(c: Circle, others: Tuple[Circle, Circle, Circle]) -> float:
    err = 0.0
    for o in others:
        dist = abs(c.z - o.z)
        target = abs(1.0 / c.k + 1.0 / o.k) if (c.k * o.k > 0) else abs(abs(1.0 / o.k) - abs(1.0 / c.k))
        err += abs(dist - target)
    return err


def descartes_circles(c1: Circle, c2: Circle, c3: Circle, tol: float = 1e-4) -> List[Circle]:
    """Return ALL distinct tangent circles for both +/- curvature and +/- complex roots."""
    k1, k2, k3 = c1.k, c2.k, c3.k
    kp, km = descartes_curvatures(k1, k2, k3)
    kz1, kz2, kz3 = k1 * c1.z, k2 * c2.z, k3 * c3.z
    root = 2.0 * cmath.sqrt(kz1 * kz2 + kz2 * kz3 + kz3 * kz1)
    s_kz = kz1 + kz2 + kz3

    found: List[Circle] = []
    for k4 in (kp, km):
        if abs(k4) < 1e-9:
            continue
        for sgn in (1.0, -1.0):
            z4 = (s_kz + sgn * root) / k4
            cand = Circle(k4, z4)
            if _tangency_residual(cand, (c1, c2, c3)) < tol:
                if not any(abs(cand.k - f.k) < 1e-4 and abs(cand.z - f.z) < 1e-4 for f in found):
                    found.append(cand)
    return found


def generate_gasket(max_curvature: float = 50.0, max_circles: int = 350) -> List[Circle]:
    """Generate full symmetric (-1, 2, 2, 3, 3) Apollonian gasket with spatial-tolerance deduplication."""
    c0 = Circle(-1.0, 0.0 + 0.0j)
    c1 = Circle(2.0, -0.5 + 0.0j)
    c2 = Circle(2.0, 0.5 + 0.0j)
    circles: List[Circle] = [c0, c1, c2]

    def is_duplicate(cand: Circle) -> bool:
        return any(abs(cand.k - c.k) < 1e-3 and abs(cand.z - c.z) < 1e-4 for c in circles)

    queue: List[Tuple[Circle, Circle, Circle]] = [(c0, c1, c2)]
    while queue and len(circles) < max_circles:
        a, b, c = queue.pop(0)
        for nxt in descartes_circles(a, b, c):
            if nxt.k <= 0.0 or nxt.k > max_curvature:
                continue
            if is_duplicate(nxt):
                continue
            circles.append(nxt)
            queue.append((a, b, nxt))
            queue.append((a, c, nxt))
            queue.append((b, c, nxt))
            if len(circles) >= max_circles:
                break
    return circles
