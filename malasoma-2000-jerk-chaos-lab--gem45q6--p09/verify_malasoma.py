#!/usr/bin/env python3
"""Boundedness and largest Lyapunov exponent verifier for Malasoma (2000) jerk system."""
import math

def malasoma(v, a):
    x, y, z = v
    return [y, z, -a * z + x * y * y - x]

def rk4_step(v, a, dt):
    k1 = malasoma(v, a)
    k2 = malasoma([v[i] + 0.5 * dt * k1[i] for i in range(3)], a)
    k3 = malasoma([v[i] + 0.5 * dt * k2[i] for i in range(3)], a)
    k4 = malasoma([v[i] + dt * k3[i] for i in range(3)], a)
    return [v[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

if __name__ == "__main__":
    a_vals = [2.035, 2.045, 2.05, 2.06, 2.08]
    bounded = 0
    for a in a_vals:
        v = [0.1, 0.5, -0.2]
        ok = True
        for _ in range(15000):
            v = rk4_step(v, a, 0.01)
            if max(abs(x) for x in v) > 1e3:
                ok = False; break
        if ok: bounded += 1
    # Estimate lambda1 at a=2.05
    v = [0.1, 0.5, -0.2]
    for _ in range(5000): v = rk4_step(v, 2.05, 0.01)
    eps = 1e-7
    v2 = [v[0] + eps, v[1], v[2]]
    s = 0.0
    steps = 20000
    for _ in range(steps):
        v = rk4_step(v, 2.05, 0.01)
        v2 = rk4_step(v2, 2.05, 0.01)
        d = math.sqrt(sum((v2[i] - v[i]) ** 2 for i in range(3)))
        s += math.log(d / eps)
        v2 = [v[i] + (v2[i] - v[i]) * (eps / d) for i in range(3)]
    l1 = s / (steps * 0.01)
    print(f"Malasoma (2000): bounded={bounded}/{len(a_vals)}, lambda1(a=2.05)={l1:.4f}")
    assert bounded == len(a_vals) and l1 > 0.03
