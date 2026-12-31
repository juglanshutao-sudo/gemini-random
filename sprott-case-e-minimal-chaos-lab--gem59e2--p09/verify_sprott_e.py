#!/usr/bin/env python3
"""Benettin RK4 maximal Lyapunov verifier for Sprott Case E (1994): dx=y*z, dy=x^2-y, dz=1-a*x."""
import math

def deriv(s, a):
    x, y, z = s
    return (y * z, x * x - y, 1.0 - a * x)

def rk4(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), a)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), a)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), a)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def lyap_sprott_e(a=4.0, dt=0.01, warmup=4000, steps=16000):
    s = (1.0, 0.0, 0.0)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        max_r = max(max_r, math.sqrt(sum(c * c for c in s)))
        d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        if d == 0.0:
            sp = (s[0] + eps, s[1], s[2])
            continue
        acc += math.log(d / eps)
        sp = tuple(s[i] + eps * (sp[i] - s[i]) / d for i in range(3))
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for a in (3.8, 4.0, 4.2):
        lam, mr = lyap_sprott_e(a)
        print(f"Sprott-E a={a}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.02 and mr < 50.0
