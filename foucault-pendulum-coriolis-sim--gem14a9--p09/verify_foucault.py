#!/usr/bin/env python3
"""Numerical verifier for P09 Foucault Pendulum Coriolis Precession."""
from __future__ import annotations

import json
import math

OMEGA_EARTH = 2.0 * math.pi / 86164.09
W0 = math.sqrt(9.81 / 67.0)


def main() -> int:
    # Paris Panthéon latitude 48.846 deg N: T_precess = 23.9345 / sin(48.846 deg) ≈ 31.79 h
    lat_paris = math.radians(48.846)
    period_paris_h = 23.93447 / math.sin(lat_paris)
    assert abs(period_paris_h - 31.79) < 0.05

    # Pole (90 deg): T_precess = 1 sidereal day (23.9345 h)
    period_pole_h = 23.93447 / math.sin(math.radians(90.0))
    assert abs(period_pole_h - 23.93447) < 1e-4

    # Natural period of 67m pendulum: T0 = 2*pi*sqrt(L/g) ≈ 16.42 s
    t0 = 2.0 * math.pi / W0
    assert abs(t0 - 16.42) < 0.05

    print(json.dumps({
        "status": "PASS",
        "paris_precession_period_h": round(period_paris_h, 2),
        "pole_precession_period_h": round(period_pole_h, 4),
        "pantheon_natural_period_s": round(t0, 2),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
