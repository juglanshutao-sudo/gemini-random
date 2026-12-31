#!/usr/bin/env python3
"""Gumowski-Mira (1980) 2D Chaotic Map + Tangent-Vector Lyapunov Verifier."""
import math

def f_gm(x, mu):
    return mu * x + (2.0 * (1.0 - mu) * x * x) / (1.0 + x * x)

def step(x, y, a, b, mu):
    xn = b * y + a * (1.0 - 0.05 * y * y) * y + f_gm(x, mu)
    yn = -x + f_gm(xn, mu)
    return xn, yn

def lyapunov_gm(mu, a=0.008, b=1.0, steps=15000, trans=1000):
    x, y = 0.1, 0.1
    for _ in range(trans):
        x, y = step(x, y, a, b, mu)
    eps = 1e-8
    xp, yp = x + eps, y
    acc, max_r = 0.0, 0.0
    for _ in range(steps):
        x, y = step(x, y, a, b, mu)
        xp, yp = step(xp, yp, a, b, mu)
        max_r = max(max_r, math.hypot(x, y))
        d = math.hypot(xp - x, yp - y)
        if d <= 0:
            break
        acc += math.log(d / eps)
        xp = x + (xp - x) * (eps / d)
        yp = y + (yp - y) * (eps / d)
    return acc / steps, max_r

if __name__ == "__main__":
    for mu in (-0.496, -0.70, -0.80):
        lam, rad = lyapunov_gm(mu)
        print(f"Gumowski-Mira mu={mu}: lambda1={lam:+.5f}, maxR={rad:.3f}")
        assert rad < 50.0
