#!/usr/bin/env python3
"""Numerical verification for Chen (1999) dual-scroll 3D chaotic attractor:
dx/dt = a*(y - x), dy/dt = (c - a)*x - x*z + c*y, dz/dt = x*y - b*z.
Uses transient-renormalized Benettin method for maximal Lyapunov exponent.
"""
import math


def chen_deriv(s, a, b, c):
    x, y, z = s
    return (a * (y - x), (c - a) * x - x * z + c * y, x * y - b * z)


def rk4_step(s, dt, a, b, c):
    k1 = chen_deriv(s, a, b, c)
    k2 = chen_deriv((s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]), a, b, c)
    k3 = chen_deriv((s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]), a, b, c)
    k4 = chen_deriv((s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]), a, b, c)
    return (
        s[0] + dt * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6.0,
        s[1] + dt * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6.0,
        s[2] + dt * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]) / 6.0,
    )


def verify_chen():
    a, b, dt, eps = 35.0, 3.0, 0.002, 1e-7
    transient, measure = 3000, 12000
    c_values = [24.0, 26.0, 28.0]
    results = {}
    for c in c_values:
        s1 = (-10.0, 0.0, 37.0)
        s2 = (-10.0 + eps, 0.0, 37.0)
        lsum = 0.0
        n_renorm = 0
        max_r = 0.0
        for step in range(transient + measure):
            s1 = rk4_step(s1, dt, a, b, c)
            s2 = rk4_step(s2, dt, a, b, c)
            r = math.sqrt(s1[0] ** 2 + s1[1] ** 2 + s1[2] ** 2)
            assert math.isfinite(r) and r < 200.0, f"Unbounded at c={c}, step={step}, r={r}"
            if r > max_r:
                max_r = r
            if (step + 1) % 10 == 0:
                dx, dy, dz = s2[0] - s1[0], s2[1] - s1[1], s2[2] - s1[2]
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                assert d > 0.0 and math.isfinite(d), f"Invalid perturbation norm at c={c}"
                if step >= transient:
                    lsum += math.log(d / eps)
                    n_renorm += 1
                scale = eps / d
                s2 = (s1[0] + dx * scale, s1[1] + dy * scale, s1[2] + dz * scale)
        lam = lsum / (n_renorm * 10 * dt)
        results[c] = (round(lam, 4), round(max_r, 2))
    assert results[28.0][0] > 1.5, f"Canonical c=28 must be chaotic, got {results[28.0]}"
    assert results[26.0][0] > 1.5, f"c=26 must be chaotic, got {results[26.0]}"
    print("PASS: Chen (1999) boundedness & Lyapunov exponents verified:", results)


if __name__ == "__main__":
    verify_chen()
