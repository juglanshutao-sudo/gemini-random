#!/usr/bin/env python3
"""P09 Sprott Case B (1994) Minimal 5-Term Chaotic Flow RK4 & Benettin Lyapunov Verifier."""
import math


def deriv(x, y, z, a=1.0):
    return (y * z, x - y, a - x * y)


def rk4_step(x, y, z, dt, a):
    k1 = deriv(x, y, z, a)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a)
    return (
        x + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0,
        y + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0,
        z + dt * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2]) / 6.0,
    )


def benettin_lyapunov(a=1.0, dt=0.02, warmup=4000, steps=15000):
    x, y, z = 0.1, 0.2, 0.3
    for _ in range(warmup):
        x, y, z = rk4_step(x, y, z, dt, a)
    eps = 1e-7
    x2, y2, z2 = x + eps, y, z
    l_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, dt, a)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt, a)
        dx, dy, dz = x2 - x, y2 - y, z2 - z
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        l_sum += math.log(dist / eps)
        scale = eps / dist
        x2, y2, z2 = x + dx * scale, y + dy * scale, z + dz * scale
        max_r = max(max_r, math.sqrt(x*x + y*y + z*z))
    return l_sum / (steps * dt), max_r


if __name__ == "__main__":
    for a in (0.8, 1.0, 1.2):
        lam1, max_r = benettin_lyapunov(a=a)
        assert lam1 > 0.1 and max_r < 20.0, f"Unexpected dynamics for a={a}: lam1={lam1}, max_r={max_r}"
        print(f"Sprott-B a={a:.1f}: lambda1={lam1:+.5f}, maxR={max_r:.3f}")
    print("SPROTT CASE B VERIFIER PASS")
