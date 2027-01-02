"""Exact Epitrochoid / Hypotrochoid planetary gear-train kinematics and arc-length geometry."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class EpitrochoidSpec:
    R: int  # Fixed sun gear radius (integer teeth proxy)
    r: int  # Rolling planet gear radius (integer teeth proxy)
    d: float  # Tracing arm distance from planet center
    mode: str = "epitrochoid"  # "epitrochoid" or "hypotrochoid"


def validate_spec(spec: EpitrochoidSpec) -> None:
    for name, val in (("R", spec.R), ("r", spec.r)):
        if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
            raise ValueError(f"{name} must be a positive integer")
    if isinstance(spec.d, bool) or not isinstance(spec.d, (int, float)) or not math.isfinite(spec.d) or spec.d < 0:
        raise ValueError("d must be a non-negative number")
    if spec.mode not in ("epitrochoid", "hypotrochoid"):
        raise ValueError("mode must be 'epitrochoid' or 'hypotrochoid'")


def closure_revolutions(R: int, r: int) -> Tuple[int, int]:
    """Return (planet_revolutions_to_close, cusp_or_lobe_count)."""
    if isinstance(R, bool) or isinstance(r, bool) or not isinstance(R, int) or not isinstance(r, int):
        raise TypeError("R and r must be integers")
    if R <= 0 or r <= 0:
        raise ValueError("R and r must be positive")
    g = math.gcd(R, r)
    revs = r // g
    lobes = R // g
    return revs, lobes


def sample_curve(spec: EpitrochoidSpec, samples_per_rev: int = 240) -> List[Tuple[float, float]]:
    validate_spec(spec)
    if isinstance(samples_per_rev, bool) or not isinstance(samples_per_rev, int) or samples_per_rev < 16:
        raise ValueError("samples_per_rev must be an integer >= 16")
    revs, _ = closure_revolutions(spec.R, spec.r)
    total = revs * samples_per_rev
    pts: List[Tuple[float, float]] = []
    R, r, d = float(spec.R), float(spec.r), float(spec.d)
    for k in range(total + 1):
        t = (2.0 * math.pi * revs * k) / total
        if spec.mode == "epitrochoid":
            ratio = (R + r) / r
            x = (R + r) * math.cos(t) - d * math.cos(ratio * t)
            y = (R + r) * math.sin(t) - d * math.sin(ratio * t)
        else:
            ratio = (R - r) / r
            x = (R - r) * math.cos(t) + d * math.cos(ratio * t)
            y = (R - r) * math.sin(t) - d * math.sin(ratio * t)
        pts.append((x, y))
    return pts


def arc_length(pts: List[Tuple[float, float]]) -> float:
    total = 0.0
    for i in range(1, len(pts)):
        total += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
    return total


def max_radius(spec: EpitrochoidSpec) -> float:
    validate_spec(spec)
    if spec.mode == "epitrochoid":
        return float(spec.R + spec.r) + float(spec.d)
    return abs(float(spec.R - spec.r)) + float(spec.d)
