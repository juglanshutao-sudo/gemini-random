#!/usr/bin/env python3
"""RK4 & Benettin max Lyapunov exponent verifier for Malasoma (2000) Parity-Invariant Cubic Jerk System:
   dx/dt = y, dy/dt = z, dz/dt = -a*z + x*y^2 - x
"""
import math


def deriv(x, y, z, a):
    return y, z, -a * z + x * y * y - x


def rk4_step(x, y, z, a, dt):
    k1 = deriv(x, y, z, a)
    k2 = deriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a)
    k3 = deriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a)
    k4 = deriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a)
    return (
        x + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        y + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        z + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )


def lyapunov(a, dt=0.015, warmup=5000, steps=25000):
    x, y, z = 0.0, 0.96, 0.0
    for _ in range(warmup):
        x, y, z = rk4_step(x, y, z, a, dt)
    eps = 1e-7
    x2, y2, z2 = x + eps, y, z
    lsum, max_r = 0.0, 0.0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, a, dt)
        x2, y2, z2 = rk4_step(x2, y2, z2, a, dt)
        max_r = max(max_r, math.sqrt(x * x + y * y + z * z))
        d = math.sqrt((x2 - x) ** 2 + (y2 - y) ** 2 + (z2 - z) ** 2)
        lsum += math.log(d / eps)
        if d <= 1e-30:
            continue
        s = eps / d
        x2, y2, z2 = x + (x2 - x) * s, y + (y2 - y) * s, z + (z2 - z) * s
    return lsum / (steps * dt), max_r


if __name__ == "__main__":
    for a in (2.03, 2.04, 2.05):
        lam, mr = lyapunov(a)
        print(f"a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.4f}")
