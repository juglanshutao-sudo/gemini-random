#!/usr/bin/env python3
"""RK4 & Benettin LLE verifier for Sprott Case A (1994) / Nosé-Hoover time-reversible chaos."""
import math


def deriv(x, y, z, a=1.0):
    return y, -x + y * z, a - y * y


def rk4(x, y, z, dt, a):
    k1 = deriv(x, y, z, a)
    k2 = deriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a)
    k3 = deriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a)
    k4 = deriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a)
    return (
        x + dt * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6.0,
        y + dt * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6.0,
        z + dt * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]) / 6.0,
    )


def benettin_lle(a=1.0, dt=0.01, warmup=4000, steps=40000):
    x, y, z = 0.0, 5.0, 0.0
    for _ in range(warmup):
        x, y, z = rk4(x, y, z, dt, a)
    eps = 1e-7
    xp, yp, zp = x + eps, y, z
    acc = 0.0
    max_r = 0.0
    sum_z = 0.0
    for _ in range(steps):
        x, y, z = rk4(x, y, z, dt, a)
        xp, yp, zp = rk4(xp, yp, zp, dt, a)
        dx, dy, dz = xp - x, yp - y, zp - z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist <= 0.0:
            raise RuntimeError("Degenerate perturbation norm dist == 0")
        acc += math.log(dist / eps)
        s = eps / dist
        xp, yp, zp = x + dx * s, y + dy * s, z + dz * s
        max_r = max(max_r, math.sqrt(x * x + y * y + z * z))
        sum_z += z
    return acc / (steps * dt), max_r, sum_z / steps


if __name__ == "__main__":
    for a in (0.9, 1.0, 1.1):
        lle, mr, mean_div = benettin_lle(a=a)
        print(f"Sprott-A a={a}: λ1={lle:+.5f}, maxR={mr:.3f}, <∇·F>=<z>={mean_div:+.5f}")
        assert lle > 0.005 and mr < 25.0 and abs(mean_div) < 0.05
