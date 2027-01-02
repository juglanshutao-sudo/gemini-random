#!/usr/bin/env python3
"""Benettin RK4 maximal Lyapunov exponent verifier for Zhou et al. (2008) chaotic system:
dx = a*(y - x), dy = b*x - x*z, dz = x*y - c*z (classic a=10, b=16, c=1)."""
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


def lyapunov(a=10.0, b=16.0, c=1.0, dt=0.005, warm=4000, steps=16000):
    s = [1.0, 1.0, 1.0]
    for _ in range(warm):
        s = rk4(s, dt, a, b, c)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    acc, max_r = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, a, b, c)
        sp = rk4(sp, dt, a, b, c)
        r = math.sqrt(sum(v * v for v in s))
        if r > max_r:
            max_r = r
        d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        if d == 0.0:
            sp = [s[0] + eps, s[1], s[2]]
            continue
        acc += math.log(d / eps)
        sp = [s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3)]
    return acc / (steps * dt), max_r


if __name__ == "__main__":
    for b_val in (14.0, 16.0, 18.0):
        lam, mr = lyapunov(10.0, b_val, 1.0)
        print(f"b={b_val}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.1 and mr < 200.0
    print("ZHOU-WU VERIFIER PASS")
