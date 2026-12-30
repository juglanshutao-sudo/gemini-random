#!/usr/bin/env python3
"""Analytical Vis-Viva verification of Hohmann vs Bi-Elliptic orbital transfer crossover (r2/r1 = 11.9388 & 15.5815)."""
from __future__ import annotations

import json
import math


def dv_hohmann(r1: float, r2: float) -> float:
    a = 0.5 * (r1 + r2)
    return abs(math.sqrt(2.0 / r1 - 1.0 / a) - math.sqrt(1.0 / r1)) + abs(math.sqrt(1.0 / r2) - math.sqrt(2.0 / r2 - 1.0 / a))


def dv_bielliptic(r1: float, r2: float, rb: float) -> float:
    a1, a2 = 0.5 * (r1 + rb), 0.5 * (r2 + rb)
    dv1 = abs(math.sqrt(2.0 / r1 - 1.0 / a1) - math.sqrt(1.0 / r1))
    dv2 = abs(math.sqrt(2.0 / rb - 1.0 / a2) - math.sqrt(2.0 / rb - 1.0 / a1))
    dv3 = abs(math.sqrt(1.0 / r2) - math.sqrt(2.0 / r2 - 1.0 / a2))
    return dv1 + dv2 + dv3


def main() -> int:
    # Verify crossover: below 11.9388 Hohmann ALWAYS wins; above 15.5815 Bi-Elliptic ALWAYS wins for any rb > r2
    cases = [
        (5.0, 50.0, "Hohmann"),
        (11.5, 500.0, "Hohmann"),
        (12.5, 500.0, "Bi-Elliptic"),
        (16.0, 20.0, "Bi-Elliptic"),
    ]
    out = []
    for ratio, rb, expected in cases:
        dh = dv_hohmann(1.0, ratio)
        db = dv_bielliptic(1.0, ratio, rb)
        winner = "Bi-Elliptic" if db < dh else "Hohmann"
        assert winner == expected, f"ratio={ratio}, rb={rb}: expected {expected}, got {winner}"
        out.append({"r2_over_r1": ratio, "rb_over_r1": rb, "dv_hohmann": round(dh, 5), "dv_bielliptic": round(db, 5), "winner": winner})
    lo, hi = 11.0, 13.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if dv_bielliptic(1.0, mid, 1e9) < dv_hohmann(1.0, mid): hi = mid
        else: lo = mid
    assert abs(lo - 11.9388) < 1e-3
    print(json.dumps({"status": "PASS", "solved_crossover_rb_inf": round(lo, 4), "cases": out}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
