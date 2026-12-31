#!/usr/bin/env python3
"""P14 Verifier: Sprott Case K (1994) Chaos System & Benettin Maximal Lyapunov Exponent."""
import math


def deriv(s, a):
    x, y, z = s
    return [x * y - z, x - y, x + a * z]


def rk4_step(s, a, dt):
    k1 = deriv(s, a)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]


def benettin_lyapunov(a, dt=0.02, warmup=2000, steps=12000):
    y = [0.1, 0.1, 0.1]
    for _ in range(warmup):
        y = rk4_step(y, a, dt)
    eps = 1e-7
    y2 = [y[0] + eps, y[1], y[2]]
    lsum, max_r = 0.0, 0.0
    for _ in range(steps):
        y = rk4_step(y, a, dt)
        y2 = rk4_step(y2, a, dt)
        dx, dy, dz = y2[0] - y[0], y2[1] - y[1], y2[2] - y[2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        lsum += math.log(d / eps)
        y2 = [y[0] + eps * dx / d, y[1] + eps * dy / d, y[2] + eps * dz / d]
        max_r = max(max_r, math.sqrt(y[0] ** 2 + y[1] ** 2 + y[2] ** 2))
    return lsum / (steps * dt), max_r


if __name__ == "__main__":
    for a in (0.28, 0.30, 0.32):
        lam, mr = benettin_lyapunov(a)
        assert lam > 0.005 and mr < 15.0, f"Unexpected Sprott K at a={a}: lam={lam}, maxR={mr}"
        print(f"Sprott-K a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
    print("SPROTT-K VERIFIER PASS")
