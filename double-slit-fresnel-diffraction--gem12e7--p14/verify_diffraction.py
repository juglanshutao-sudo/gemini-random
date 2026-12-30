#!/usr/bin/env python3
"""Numerical verification for P14 Double-Slit Interference & Fraunhofer Diffraction."""
import json
import math


def intensity(theta: float, d: float, a: float, lam: float) -> float:
    s = math.sin(theta)
    beta = math.pi * a * s / lam
    delta = math.pi * d * s / lam
    sinc_b = 1.0 if abs(beta) < 1e-12 else math.sin(beta) / beta
    return (math.cos(delta) ** 2) * (sinc_b ** 2)


def main() -> int:
    lam = 532e-9
    a = 30e-6
    d = 120e-6  # d/a = 4 -> 4th interference maximum coincides with 1st diffraction minimum!
    assert abs(intensity(0.0, d, a, lam) - 1.0) < 1e-12
    # Missing order m=4: sin(theta) = 4*lam/d = lam/a -> beta = pi -> intensity = 0
    theta_m4 = math.asin(4 * lam / d)
    i_m4 = intensity(theta_m4, d, a, lam)
    assert i_m4 < 1e-15, f"Expected missing order m=4 to vanish, got {i_m4}"
    # First constructive maximum m=1: sin(theta) = lam/d -> beta = pi/4 -> sinc(pi/4)^2 = (2*sqrt(2)/pi)^2
    theta_m1 = math.asin(lam / d)
    expected_m1 = (math.sin(math.pi / 4) / (math.pi / 4)) ** 2
    assert abs(intensity(theta_m1, d, a, lam) - expected_m1) < 1e-12
    print(json.dumps({
        "status": "PASS",
        "d_over_a": d / a,
        "I_center": 1.0,
        "I_m1": round(expected_m1, 6),
        "I_missing_order_m4": i_m4,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
