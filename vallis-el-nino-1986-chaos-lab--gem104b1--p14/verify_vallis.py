#!/usr/bin/env python3
"""Verify Vallis (1986) El Nino 3D ocean-atmosphere chaos & Benettin Lyapunov exponent (Batch 104 P14)."""
import math

def deriv(s, B, C, p):
    x, y, z = s
    dx = B * y - C * (x + p)
    dy = x * z - y
    dz = -x * y - z + 1.0
    return (dx, dy, dz)

def rk4(s, dt, B, C, p):
    k1 = deriv(s, B, C, p)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), B, C, p)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), B, C, p)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), B, C, p)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def benettin_lyap(B, C=3.0, p=0.0, dt=0.005, warm=4000, steps=16000):
    s = (0.5, 0.2, 0.8)
    for _ in range(warm):
        s = rk4(s, dt, B, C, p)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, B, C, p)
        sp = rk4(sp, dt, B, C, p)
        max_r = max(max_r, math.sqrt(sum(v * v for v in s)))
        d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        if d > 0:
            acc += math.log(d / eps)
            sp = tuple(s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3))
    return acc / (steps * dt), max_r

def main():
    for B in [102.0, 115.0, 130.0]:
        l1, mr = benettin_lyap(B)
        print(f"Vallis(B={B}, C=3, p=0): λ₁={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.3 and mr < 100.0

if __name__ == "__main__":
    main()
