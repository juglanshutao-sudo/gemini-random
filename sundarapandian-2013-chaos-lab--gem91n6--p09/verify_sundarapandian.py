#!/usr/bin/env python3
"""Sundarapandian-Pehlivan (2012) 3D Chaotic System Benettin Largest Lyapunov Exponent Verifier."""
import math

def deriv(s, a, b, c):
    x, y, z = s
    return (a * (y - x), b * x - x * z, x * y - c * z)

def rk4(s, dt, a, b, c):
    k1 = deriv(s, a, b, c)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, b, c)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, b, c)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a, b, c)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def lyapunov(a=10.0, b=40.0, c=2.5, dt=0.005, warm=4000, steps=16000):
    s = [1.0, 1.0, 1.0]
    for _ in range(warm):
        s = rk4(s, dt, a, b, c)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    acc, max_r = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, a, b, c)
        sp = rk4(sp, dt, a, b, c)
        max_r = max(max_r, math.sqrt(sum(v * v for v in s)))
        d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        ds = max(d, 1e-15)
        acc += math.log(ds / eps)
        sp = [s[i] + (sp[i] - s[i]) * (eps / ds) for i in range(3)]
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for b in (35.0, 40.0, 45.0):
        l1, mr = lyapunov(b=b)
        assert l1 > 0.5 and mr < 200.0
        print(f"Sundarapandian-Pehlivan b={b}: lambda1={l1:+.5f}, maxR={mr:.3f}")
