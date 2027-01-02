#!/usr/bin/env python3
"""Benettin largest Lyapunov exponent verifier for Lorenz-96 (N=8) atmospheric ring model."""
import math


def deriv(x, F):
    n = len(x)
    return [(x[(i + 1) % n] - x[(i - 2) % n]) * x[(i - 1) % n] - x[i] + F for i in range(n)]


def rk4_step(x, dt, F):
    n = len(x)
    k1 = deriv(x, F)
    k2 = deriv([x[i] + 0.5 * dt * k1[i] for i in range(n)], F)
    k3 = deriv([x[i] + 0.5 * dt * k2[i] for i in range(n)], F)
    k4 = deriv([x[i] + dt * k3[i] for i in range(n)], F)
    return [x[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(n)]


def benettin_l96(F, N=8, dt=0.01, warmup=2000, steps=12000):
    x = [F] * N
    x[0] += 0.01
    for _ in range(warmup):
        x = rk4_step(x, dt, F)
    eps = 1e-7
    y = x[:]
    y[0] += eps
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        x = rk4_step(x, dt, F)
        y = rk4_step(y, dt, F)
        dist = math.sqrt(sum((y[i] - x[i]) ** 2 for i in range(N)))
        acc += math.log(dist / eps)
        scale = eps / dist
        y = [x[i] + (y[i] - x[i]) * scale for i in range(N)]
        max_r = max(max_r, math.sqrt(sum(v * v for v in x)))
    return acc / (steps * dt), max_r


if __name__ == "__main__":
    for F in (6.0, 8.0, 12.0):
        lam, mr = benettin_l96(F)
        print(f"F={F:4.1f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.2 and mr < 200.0
    print("LORENZ-96 VERIFIER PASS")
