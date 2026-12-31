#!/usr/bin/env python3
"""P14 Chua's Double-Scroll Chaotic Circuit RK4 & Benettin Lyapunov Verifier."""
import math


def chua_h(x, m0=-8.0/7.0, m1=-5.0/7.0):
    return m1 * x + 0.5 * (m0 - m1) * (abs(x + 1.0) - abs(x - 1.0))


def deriv(x, y, z, alpha=15.6, beta=28.0):
    return (alpha * (y - x - chua_h(x)), x - y + z, -beta * y)


def rk4_step(x, y, z, dt, alpha, beta):
    k1 = deriv(x, y, z, alpha, beta)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], alpha, beta)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], alpha, beta)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], alpha, beta)
    return (
        x + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0,
        y + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0,
        z + dt * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2]) / 6.0,
    )


def benettin_lyapunov(alpha=15.6, beta=28.0, dt=0.01, warmup=4000, steps=18000):
    x, y, z = 0.7, 0.0, 0.0
    for _ in range(warmup):
        x, y, z = rk4_step(x, y, z, dt, alpha, beta)
    eps = 1e-7
    x2, y2, z2 = x + eps, y, z
    l_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, dt, alpha, beta)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt, alpha, beta)
        dx, dy, dz = x2 - x, y2 - y, z2 - z
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        l_sum += math.log(dist / eps)
        scale = eps / dist
        x2, y2, z2 = x + dx * scale, y + dy * scale, z + dz * scale
        max_r = max(max_r, math.sqrt(x*x + y*y + z*z))
    return l_sum / (steps * dt), max_r


if __name__ == "__main__":
    for alpha in (15.2, 15.6, 16.0):
        lam1, max_r = benettin_lyapunov(alpha=alpha, beta=28.0)
        assert lam1 > 0.1 and max_r < 20.0, f"Unexpected Chua dynamics for alpha={alpha}: lam1={lam1}, max_r={max_r}"
        print(f"Chua alpha={alpha:.1f}: lambda1={lam1:+.5f}, maxR={max_r:.3f}")
    print("CHUA CIRCUIT VERIFIER PASS")
