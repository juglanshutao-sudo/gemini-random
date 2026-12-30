#!/usr/bin/env python3
"""Boundedness and largest Lyapunov exponent verifier for Ma-Chen (2001) finance chaos system."""
import math

def machen(v, a, b, c):
    x, y, z = v
    return [z + (y - a) * x, 1.0 - b * y - x * x, -x - c * z]

def rk4_step(v, a, b, c, dt):
    k1 = machen(v, a, b, c)
    k2 = machen([v[i] + 0.5 * dt * k1[i] for i in range(3)], a, b, c)
    k3 = machen([v[i] + 0.5 * dt * k2[i] for i in range(3)], a, b, c)
    k4 = machen([v[i] + dt * k3[i] for i in range(3)], a, b, c)
    return [v[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

if __name__ == "__main__":
    params = [(0.9, 0.2, 1.2), (0.85, 0.2, 1.2), (0.95, 0.2, 1.15), (0.9, 0.18, 1.2), (0.9, 0.22, 1.15)]
    bounded = 0
    for a, b, c in params:
        v = [1.0, 2.0, -0.5]
        ok = True
        for _ in range(15000):
            v = rk4_step(v, a, b, c, 0.01)
            if max(abs(x) for x in v) > 1e3:
                ok = False; break
        if ok: bounded += 1
    v = [1.0, 2.0, -0.5]
    for _ in range(5000): v = rk4_step(v, 0.9, 0.2, 1.2, 0.01)
    eps = 1e-7
    v2 = [v[0] + eps, v[1], v[2]]
    s = 0.0
    steps = 20000
    for _ in range(steps):
        v = rk4_step(v, 0.9, 0.2, 1.2, 0.01)
        v2 = rk4_step(v2, 0.9, 0.2, 1.2, 0.01)
        d = math.sqrt(sum((v2[i] - v[i]) ** 2 for i in range(3)))
        s += math.log(d / eps)
        v2 = [v[i] + (v2[i] - v[i]) * (eps / d) for i in range(3)]
    l1 = s / (steps * 0.01)
    print(f"Ma-Chen (2001): bounded={bounded}/{len(params)}, lambda1(0.9,0.2,1.2)={l1:.4f}")
    assert bounded == len(params) and l1 > 0.04
