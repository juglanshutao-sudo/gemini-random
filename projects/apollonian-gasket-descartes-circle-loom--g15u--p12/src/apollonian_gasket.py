"""Apollonian Gasket packing engine via Complex Descartes Circle Theorem (Lagarias et al. 2002)."""

import cmath
from collections import deque
from dataclasses import dataclass
import math
from typing import List, Tuple


@dataclass(frozen=True)
class Circle:
    k: float  # signed curvature (1/r; negative for outer bounding circle)
    z: complex  # center in complex plane

    @property
    def radius(self) -> float:
        return abs(1.0 / self.k)


def descartes_curvatures(k1: float, k2: float, k3: float) -> Tuple[float, float]:
    disc = max(0.0, k1 * k2 + k2 * k3 + k3 * k1)
    s = 2.0 * math.sqrt(disc)
    base = k1 + k2 + k3
    return base + s, base - s


def descartes_circles(c1: Circle, c2: Circle, c3: Circle) -> List[Circle]:
    """Compute the two Soddy tangent circles via Complex Descartes Theorem."""
    k1, k2, k3 = c1.k, c2.k, c3.k
    z1, z2, z3 = c1.z, c2.z, c3.z
    kp, km = descartes_curvatures(k1, k2, k3)
    zk_sum = k1 * z1 + k2 * z2 + k3 * z3
    zk_term = 2.0 * cmath.sqrt(k1 * k2 * z1 * z2 + k2 * k3 * z2 * z3 + k3 * k1 * z3 * z1)

    out: List[Circle] = []
    for k4 in (kp, km):
        if abs(k4) < 1e-9:
            continue
        # Pick the sign of zk_term that satisfies tangency to all 3 parent circles
        best_c = None
        best_err = float("inf")
        for sgn in (1.0, -1.0):
            z4 = (zk_sum + sgn * zk_term) / k4
            cand = Circle(k4, z4)
            err = sum(abs(abs(cand.z - p.z) - abs(1.0 / cand.k + 1.0 / p.k)) for p in (c1, c2, c3))
            if err < best_err:
                best_err = err
                best_c = cand
        if best_c is not None and best_err < 1e-3:
            out.append(best_c)
    return out


def generate_gasket(max_curvature: float = 40.0, max_circles: int = 400) -> List[Circle]:
    """Generate classic symmetric (-1, 2, 2, 3) Apollonian gasket via BFS."""
    c0 = Circle(-1.0, 0.0 + 0.0j)
    c1 = Circle(2.0, -0.5 + 0.0j)
    c2 = Circle(2.0, 0.5 + 0.0j)
    circles = [c0, c1, c2]
    seen = {(round(c.k, 3), round(c.z.real, 4), round(c.z.imag, 4)) for c in circles}

    q = deque([(c0, c1, c2)])
    while q and len(circles) < max_circles:
        a, b, c = q.popleft()
        for cand in descartes_circles(a, b, c):
            if cand.k <= 0 or cand.k > max_curvature:
                continue
            key = (round(cand.k, 3), round(cand.z.real, 4), round(cand.z.imag, 4))
            if key in seen:
                continue
            seen.add(key)
            circles.append(cand)
            q.append((a, b, cand))
            q.append((b, c, cand))
            q.append((c, a, cand))
            if len(circles) >= max_circles:
                break
    return circles
