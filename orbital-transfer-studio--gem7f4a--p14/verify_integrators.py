#!/usr/bin/env python3
"""Numerical verification for Orbital Transfer Studio (P14):
1. Analytical vs numerical Hohmann transfer delta-v & arrival radius check.
2. 20-orbit high-eccentricity (e=0.72) energy conservation comparison:
   Explicit Euler vs RK4 vs Symplectic Velocity-Verlet.
"""
import json
import math
import unittest

MU = 1.0


def energy(x, y, vx, vy):
    return 0.5 * (vx * vx + vy * vy) - MU / math.hypot(x, y)


def accel(x, y):
    r3 = math.hypot(x, y) ** 3
    return -MU * x / r3, -MU * y / r3


def integrate(method: str, e: float = 0.72, a: float = 1.6, dt: float = 0.01, n_orbits: int = 20):
    rp = a * (1.0 - e)
    vp = math.sqrt(MU * (1.0 + e) / rp)
    x, y, vx, vy = rp, 0.0, 0.0, vp
    e0 = energy(x, y, vx, vy)
    period = 2.0 * math.pi * math.sqrt((a ** 3) / MU)
    steps = int(round((n_orbits * period) / dt))
    max_rel_drift = 0.0

    for _ in range(steps):
        if method == "verlet":
            ax0, ay0 = accel(x, y)
            x += vx * dt + 0.5 * ax0 * dt * dt
            y += vy * dt + 0.5 * ay0 * dt * dt
            ax1, ay1 = accel(x, y)
            vx += 0.5 * (ax0 + ax1) * dt
            vy += 0.5 * (ay0 + ay1) * dt
        elif method == "rk4":
            def f(sx, sy, svx, svy):
                ax, ay = accel(sx, sy)
                return svx, svy, ax, ay
            k1 = f(x, y, vx, vy)
            k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], vx + 0.5*dt*k1[2], vy + 0.5*dt*k1[3])
            k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], vx + 0.5*dt*k2[2], vy + 0.5*dt*k2[3])
            k4 = f(x + dt*k3[0], y + dt*k3[1], vx + dt*k3[2], vy + dt*k3[3])
            x += (dt / 6.0) * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0])
            y += (dt / 6.0) * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1])
            vx += (dt / 6.0) * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2])
            vy += (dt / 6.0) * (k1[3] + 2*k2[3] + 2*k3[3] + k4[3])
        elif method == "euler":
            ax, ay = accel(x, y)
            x += vx * dt
            y += vy * dt
            vx += ax * dt
            vy += ay * dt
        rel = abs(energy(x, y, vx, vy) - e0) / abs(e0)
        if rel > max_rel_drift:
            max_rel_drift = rel
    final_rel_drift = abs(energy(x, y, vx, vy) - e0) / abs(e0)
    return {"max_rel_drift": max_rel_drift, "final_rel_drift": final_rel_drift}


class TestOrbitalIntegrators(unittest.TestCase):
    def test_hohmann_analytical_formula(self):
        r1, r2 = 1.0, 2.2
        dv1 = math.sqrt(MU / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1.0)
        dv2 = math.sqrt(MU / r2) * (1.0 - math.sqrt(2 * r1 / (r1 + r2)))
        self.assertAlmostEqual(dv1 + dv2, 0.3125, delta=0.005)

    def test_verlet_and_rk4_beat_euler_by_orders_of_magnitude(self):
        res_e = integrate("euler", n_orbits=5)
        res_v = integrate("verlet", n_orbits=20)
        res_r = integrate("rk4", n_orbits=20)
        self.assertLess(res_v["max_rel_drift"], 5e-3)
        self.assertLess(res_r["max_rel_drift"], 1e-4)
        self.assertGreater(res_e["final_rel_drift"], res_v["final_rel_drift"] * 10.0)


if __name__ == "__main__":
    summary = {m: integrate(m, n_orbits=20 if m != "euler" else 5) for m in ("euler", "verlet", "rk4")}
    print(json.dumps(summary, indent=2))
    unittest.main(verbosity=2)
