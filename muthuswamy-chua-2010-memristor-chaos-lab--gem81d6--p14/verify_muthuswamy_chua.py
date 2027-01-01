#!/usr/bin/env python3
"""
P14: Muthuswamy-Chua (2010) Simplest Chaotic Memristor Circuit — Benettin Lyapunov Verifier
dx = y, dy = -x/3 + y/2 - y*z^2/2, dz = -y - alpha*z + y*z
Batch: 20270101-gem-81d6 (gem81d6)
"""
import math


def deriv(s, alpha):
    x, y, z = s
    return (y, -x / 3.0 + 0.5 * y * (1.0 - z * z), -y - alpha * z + y * z)


def rk4(s, dt, alpha):
    k1 = deriv(s, alpha)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), alpha)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), alpha)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), alpha)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))


def lyapunov(alpha=0.6, dt=0.02, warmup=4000, steps=12000):
    s = (0.1, 0.0, 0.0)
    for _ in range(warmup):
        s = rk4(s, dt, alpha)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, alpha)
        sp = rk4(sp, dt, alpha)
        dx, dy, dz = sp[0] - s[0], sp[1] - s[1], sp[2] - s[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        lsum += math.log(dist / eps)
        sp = (s[0] + dx * eps / dist, s[1] + dy * eps / dist, s[2] + dz * eps / dist)
        r = math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])
        if r > max_r:
            max_r = r
    return lsum / (steps * dt), max_r


if __name__ == "__main__":
    for alpha in [0.55, 0.58, 0.60]:
        lam, mr = lyapunov(alpha)
        print(f"Muthuswamy-Chua alpha={alpha}: lambda1={lam:+.5f} maxR={mr:.3f}")
