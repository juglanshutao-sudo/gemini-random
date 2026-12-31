#!/usr/bin/env python3
"""
P14: Qi (2008) 3D Quadratic Cross-Product Chaotic System & Benettin Lyapunov Verifier
dx/dt = a*(y - x) + y*z
dy/dt = c*x - y - x*z
dz/dt = x*y - b*z
Standard chaotic regime: a=35, b=8/3, c in {75, 80, 90} (Qi et al. 2005/2008).
"""
import math


def qi_rhs(state, a=35.0, b=8.0 / 3.0, c=80.0):
    x, y, z = state
    return (a * (y - x) + y * z, c * x - y - x * z, x * y - b * z)


def rk4(s, dt, a, b, c):
    k1 = qi_rhs(s, a, b, c)
    k2 = qi_rhs((s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]), a, b, c)
    k3 = qi_rhs((s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]), a, b, c)
    k4 = qi_rhs((s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]), a, b, c)
    return (
        s[0] + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        s[1] + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        s[2] + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )


def estimate_lyapunov(c_val, dt=0.002, transient=2000, steps=10000):
    a, b = 35.0, 8.0 / 3.0
    s1 = (1.0, 2.0, 3.0)
    for _ in range(transient):
        s1 = rk4(s1, dt, a, b, c_val)
    eps = 1e-6
    s2 = (s1[0] + eps, s1[1], s1[2])
    lyap_sum = 0.0
    max_r = 0.0
    renorm = 5
    n_ren = 0
    for i in range(1, steps + 1):
        s1 = rk4(s1, dt, a, b, c_val)
        s2 = rk4(s2, dt, a, b, c_val)
        max_r = max(max_r, math.sqrt(s1[0] ** 2 + s1[1] ** 2 + s1[2] ** 2))
        if i % renorm == 0:
            dx, dy, dz = s2[0] - s1[0], s2[1] - s1[1], s2[2] - s1[2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d > 0:
                lyap_sum += math.log(d / eps)
                sc = eps / d
                s2 = (s1[0] + dx * sc, s1[1] + dy * sc, s1[2] + dz * sc)
                n_ren += 1
    return lyap_sum / (n_ren * renorm * dt), max_r


if __name__ == "__main__":
    for c_val in (75.0, 80.0, 90.0):
        lam1, max_r = estimate_lyapunov(c_val)
        print(f"c={c_val:.1f}: lambda1={lam1:+.5f} maxR={max_r:.3f}")
        assert lam1 > 2.0 and max_r < 250.0
    print("QI-2008 CHAOS VERIFIER PASS")
