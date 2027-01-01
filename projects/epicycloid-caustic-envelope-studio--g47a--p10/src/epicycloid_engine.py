"""Epicycloid & Optical Caustic Envelope parametric geometry engine (P10 V2)."""
from __future__ import annotations

import math
from typing import Dict, List, Tuple


def _check_pos_finite(name: str, val: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return float(val)


def epicycloid_point(R: float, r: float, t: float) -> Tuple[float, float]:
    R = _check_pos_finite("R", R)
    r = _check_pos_finite("r", r)
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t):
        raise ValueError("t must be finite")
    s = R + r
    ratio = s / r
    return s * math.cos(t) - r * math.cos(ratio * t), s * math.sin(t) - r * math.sin(ratio * t)


def epicycloid_curve(R: float, r: float, samples: int = 720, turns: int = 1) -> List[Tuple[float, float]]:
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 8:
        raise ValueError("samples must be an integer >= 8")
    if isinstance(turns, bool) or not isinstance(turns, int) or turns < 1:
        raise ValueError("turns must be an integer >= 1")
    t_max = 2.0 * math.pi * turns
    return [epicycloid_point(R, r, t_max * i / samples) for i in range(samples + 1)]


def caustic_chords(n_rays: int, multiplier: float = 2.0, radius: float = 1.0) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    if isinstance(n_rays, bool) or not isinstance(n_rays, int) or n_rays < 4:
        raise ValueError("n_rays must be an integer >= 4")
    radius = _check_pos_finite("radius", radius)
    if isinstance(multiplier, bool) or not isinstance(multiplier, (int, float)) or not math.isfinite(multiplier):
        raise ValueError("multiplier must be finite")
    chords = []
    for i in range(n_rays):
        th1 = 2.0 * math.pi * i / n_rays
        th2 = multiplier * th1
        chords.append(((radius * math.cos(th1), radius * math.sin(th1)), (radius * math.cos(th2), radius * math.sin(th2))))
    return chords


def exact_cusp_metrics(k: int, r: float) -> Dict[str, float]:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer >= 1")
    r = _check_pos_finite("r", r)
    return {
        "cusps": float(k),
        "R": k * r,
        "r": r,
        "arc_length": 8.0 * (k + 1) * r,
        "enclosed_area": math.pi * (r ** 2) * (k + 1) * (k + 2),
    }
