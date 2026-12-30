#!/usr/bin/env python3
"""Numerical verifier for P14 Snell's Law, Fresnel Reflectance & Cauchy Prism Dispersion."""
from __future__ import annotations

import json
import math


def n_cauchy(A: float, B: float, nm: float) -> float:
    um = nm / 1000.0
    return A + B / (um * um)


def main() -> int:
    # N-BK7 Cauchy dispersion check
    n_d = n_cauchy(1.5046, 0.00420, 589.0)
    n_f = n_cauchy(1.5046, 0.00420, 486.0)
    n_c = n_cauchy(1.5046, 0.00420, 656.0)
    abbe = (n_d - 1.0) / (n_f - n_c)
    assert 1.51 < n_d < 1.52 and 60.0 < abbe < 68.0

    # Brewster angle check: Rp == 0 at theta_B = atan(n_d)
    theta_b = math.atan(n_d)
    sin_t2 = math.sin(theta_b) / n_d
    cos_t1 = math.cos(theta_b)
    cos_t2 = math.sqrt(1.0 - sin_t2 * sin_t2)
    rp = ((n_d * cos_t1 - cos_t2) / (n_d * cos_t1 + cos_t2)) ** 2
    assert rp < 1e-12, f"Expected Rp=0 at Brewster angle, got {rp}"

    # Minimum deviation of 60 deg prism: D_min = 2*asin(n * sin(30 deg)) - 60 deg
    d_min_deg = math.degrees(2.0 * math.asin(n_d * math.sin(math.radians(30.0))) - math.radians(60.0))
    assert 38.0 < d_min_deg < 39.5

    print(json.dumps({
        "status": "PASS",
        "nbk7_n589": round(n_d, 4),
        "nbk7_abbe_vd": round(abbe, 2),
        "brewster_angle_deg": round(math.degrees(theta_b), 2),
        "rp_at_brewster": round(rp, 12),
        "min_deviation_60deg_prism": round(d_min_deg, 2),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
