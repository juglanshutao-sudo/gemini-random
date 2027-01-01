#!/usr/bin/env python3
"""
P09: Shilnikov (1965) / Arneodo-Coullet-Tresser Cubic Jerk Chaos — Benettin Lyapunov Verifier
dx = y, dy = z, dz = -a*z - b*y + c*x*(1 - x^2)
Batch: 20270101-gem-81d6 (gem81d6)
"""
import math


def deriv(s, a, b, c):
    x, y, z = s
    return (y, z, -a * z - b * y + c * x * (1.0 - x * x))


def rk4(s, dt, a, b, c):
    k1 = deriv(s, a, b, c)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), a, b, c)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), a, b, c)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), a, b, c)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))


def lyapunov(a=0.4, b=1.1, c=0.45, dt=0.02, warmup=4000, steps=12000):
    s = (0.1, 0.0, 0.0)
    for _ in range(warmup):
        s = rk4(s, dt, a, b, c)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a, b, c)
        sp = rk4(sp, dt, a, b, c)
        dx, dy, dz = sp[0] - s[0], sp[1] - s[1], sp[2] - s[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        lsum += math.log(dist / eps)
        sp = (s[0] + dx * eps / dist, s[1] + dy * eps / dist, s[2] + dz * eps / dist)
        r = math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])
        if r > max_r:
            max_r = r
    return lsum / (steps * dt), max_r


if __name__ == "__main__":
    for c_val in [0.50, 0.54, 0.58]:
        lam, mr = lyapunov(0.4, 1.1, c_val)
        print(f"Shilnikov a=0.4 b=1.1 c={c_val}: lambda1={lam:+.5f} maxR={mr:.3f}")
