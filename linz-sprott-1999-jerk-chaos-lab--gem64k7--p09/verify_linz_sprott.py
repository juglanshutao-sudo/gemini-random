#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for Linz-Sprott (1999) Jerk Chaos:
dx/dt = y, dy/dt = z, dz/dt = -A*z - y + |x| - 1 (classic A = 0.6)."""
import math


def deriv(s, A):
    x, y, z = s
    return (y, z, -A * z - y + abs(x) - 1.0)


def rk4(s, dt, A):
    k1 = deriv(s, A)
    k2 = deriv((s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]), A)
    k3 = deriv((s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]), A)
    k4 = deriv((s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]), A)
    return (
        s[0] + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        s[1] + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        s[2] + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )


def benettin_lyap(A, dt=0.01, warm=5000, steps=40000, eps=1e-7):
    s = (0.1, 0.1, 0.1)
    for _ in range(warm):
        s = rk4(s, dt, A)
    p = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, A)
        p = rk4(p, dt, A)
        dx, dy, dz = p[0] - s[0], p[1] - s[1], p[2] - s[2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        acc += math.log(d / eps)
        scale = eps / d
        p = (s[0] + dx * scale, s[1] + dy * scale, s[2] + dz * scale)
        max_r = max(max_r, math.sqrt(s[0] ** 2 + s[1] ** 2 + s[2] ** 2))
    return acc / (steps * dt), max_r


if __name__ == "__main__":
    for A in (0.58, 0.60, 0.63):
        l1, mr = benettin_lyap(A)
        print(f"A={A:.2f} | lambda1={l1:+.5f} | maxR={mr:.3f}")
        assert l1 > 0.01 and mr < 20.0, f"Unexpected behavior at A={A}"
    print("LINZ-SPROTT VERIFIER PASS")
