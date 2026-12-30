#!/usr/bin/env python3
"""Independent RK4 numerical verifier for P09 Coupled Pendulums & Normal Modes."""
from __future__ import annotations

import json
import math

G = 9.81


def deriv(st: list[float], km: float, L: float) -> list[float]:
    th1, w1, th2, w2 = st
    gL = G / L
    return [w1, -gL * math.sin(th1) - km * (th1 - th2), w2, -gL * math.sin(th2) - km * (th2 - th1)]


def rk4_step(st: list[float], dt: float, km: float, L: float) -> list[float]:
    k1 = deriv(st, km, L)
    k2 = deriv([v + 0.5 * dt * k for v, k in zip(st, k1)], km, L)
    k3 = deriv([v + 0.5 * dt * k for v, k in zip(st, k2)], km, L)
    k4 = deriv([v + dt * k for v, k in zip(st, k3)], km, L)
    return [v + (dt / 6.0) * (a + 2 * b + 2 * c + d) for v, a, b, c, d in zip(st, k1, k2, k3, k4)]


def energy(st: list[float], km: float, L: float) -> float:
    th1, w1, th2, w2 = st
    return (
        0.5 * L * L * (w1 * w1 + w2 * w2)
        + G * L * ((1.0 - math.cos(th1)) + (1.0 - math.cos(th2)))
        + 0.5 * km * L * L * (th1 - th2) ** 2
    )


def main() -> int:
    km, L = 1.2, 1.0
    st = [0.35, 0.0, 0.0, 0.0]
    e0 = energy(st, km, L)
    dt = 0.005
    for _ in range(4000):  # 20 seconds
        st = rk4_step(st, dt, km, L)
    e1 = energy(st, km, L)
    rel_drift = abs(e1 - e0) / e0
    assert rel_drift < 1e-6, f"Energy drift too large: {rel_drift}"

    w1 = math.sqrt(G / L)
    w2 = math.sqrt(G / L + 2.0 * km)
    t_beat = 2.0 * math.pi / (w2 - w1)
    assert abs(w1 - 3.1321) < 0.005 and abs(w2 - 3.4943) < 0.005
    print(
        json.dumps(
            {
                "status": "PASS",
                "omega1_rad_s": round(w1, 4),
                "omega2_rad_s": round(w2, 4),
                "beat_period_s": round(t_beat, 3),
                "energy_rel_drift_20s": round(rel_drift, 10),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
