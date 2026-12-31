#!/usr/bin/env python3
"""Benettin largest Lyapunov exponent verifier for Sprott Case O (1994).
dx = y, dy = x - z, dz = x + x*z + a*y (canonical a = 2.7).
"""
import math

def deriv(s, a):
    x, y, z = s
    return (y, x - z, x + x * z + a * y)

def rk4(s, a, dt):
    k1 = deriv(s, a)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), a)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), a)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), a)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def lyapunov(a, dt=0.01, warmup=4000, steps=18000):
    s = (0.1, 0.1, 0.1)
    for _ in range(warmup):
        s = rk4(s, a, dt)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, a, dt)
        sp = rk4(sp, a, dt)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0] - s[0], sp[1] - s[1], sp[2] - s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        if d <= 0.0 or not math.isfinite(d):
            raise RuntimeError(f"Trajectory diverged for a={a}")
        acc += math.log(d / eps)
        sp = (s[0] + eps * dx / d, s[1] + eps * dy / d, s[2] + eps * dz / d)
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for a in (2.65, 2.68, 2.70):
        l1, mr = lyapunov(a)
        print(f"Sprott-O a={a:.2f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.01 and mr < 20.0
