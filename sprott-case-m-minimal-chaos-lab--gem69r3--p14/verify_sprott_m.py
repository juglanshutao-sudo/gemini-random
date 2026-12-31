#!/usr/bin/env python3
"""Benettin largest Lyapunov exponent verifier for Sprott Case M (1994): dx=-z, dy=-x^2-y, dz=a+1.7*x+y."""
import math

def deriv(s, a, b=1.7):
    x, y, z = s
    return (-z, -x * x - y, a + b * x + y)

def rk4(s, dt, a, b=1.7):
    k1 = deriv(s, a, b)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), a, b)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), a, b)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), a, b)
    return tuple(s[i] + dt * (k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) / 6.0 for i in range(3))

def lyapunov(a, dt=0.01, transient=3000, steps=15000):
    s = (0.0, 0.0, 0.0)
    for _ in range(transient):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc, max_r = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        d = math.sqrt(sum((sp[i] - s[i])**2 for i in range(3)))
        acc += math.log(d / eps)
        sp = tuple(s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3))
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for a in (1.60, 1.65, 1.70):
        lam, mr = lyapunov(a)
        print(f"Sprott-M a={a}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.01 and mr < 100.0
