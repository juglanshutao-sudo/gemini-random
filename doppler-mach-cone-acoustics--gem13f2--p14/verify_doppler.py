#!/usr/bin/env python3
"""Numerical verifier for Acoustic Doppler Shift & Supersonic Mach Cone (P14)."""
import json
import math


def verify() -> int:
    f0 = 440.0
    # Subsonic M = 0.5
    f_app = f0 / (1.0 - 0.5)
    f_rec = f0 / (1.0 + 0.5)
    assert abs(f_app - 880.0) < 1e-9
    assert abs(f_rec - (440.0 / 1.5)) < 1e-9

    # Supersonic M = 2.0 -> Mach half-angle mu = arcsin(1/2) = 30 deg
    mu_deg = math.degrees(math.asin(1.0 / 2.0))
    assert abs(mu_deg - 30.0) < 1e-9

    # Tangent envelope check: at time t, circle emitted at t0 has center x(t0) = M*c*t0 and radius c*(t-t0).
    # Distance from wavefront center to Mach line y = (x_src - x) * tan(mu) must equal radius c*(t-t0).
    M, c, t, t0 = 2.0, 343.0, 1.0, 0.4
    x_src = M * c * t
    x_c = M * c * t0
    r = c * (t - t0)
    mu = math.asin(1.0 / M)
    perp_dist = (x_src - x_c) * math.sin(mu)
    assert abs(perp_dist - r) < 1e-9

    print(json.dumps({
        "status": "PASS",
        "subsonic_M0.5_approach_Hz": round(f_app, 2),
        "subsonic_M0.5_recede_Hz": round(f_rec, 2),
        "supersonic_M2.0_mach_angle_deg": round(mu_deg, 4),
        "tangent_envelope_err": abs(perp_dist - r),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(verify())
