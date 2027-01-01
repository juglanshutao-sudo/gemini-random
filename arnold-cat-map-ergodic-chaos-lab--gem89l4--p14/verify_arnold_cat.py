#!/usr/bin/env python3
"""
P14: Arnold's Cat Map (Area-Preserving Hyperbolic Torus Automorphism) Verifier
T(x, y) = (2x + y, x + y) mod 1
Analytical Lyapunov exponents: ln((3 + sqrt(5))/2) = +0.9624236501192069 and -0.9624236501192069
"""
import math

EXACT_L1 = math.log((3.0 + math.sqrt(5.0)) / 2.0)

def benettin_lyapunov(steps=20000):
    vx, vy = 1.0, 0.37
    lsum = 0.0
    for _ in range(steps):
        nvx = 2.0 * vx + vy
        nvy = vx + vy
        nrm = math.hypot(nvx, nvy)
        lsum += math.log(nrm)
        vx, vy = nvx / nrm, nvy / nrm
    return lsum / steps

def discrete_period(N: int) -> int:
    # Matrix [[2, 1], [1, 1]]^p == I (mod N)
    a, b, c, d = 1, 0, 0, 1
    for p in range(1, 6 * N + 5):
        a, b, c, d = (2*a + c) % N, (2*b + d) % N, (a + c) % N, (b + d) % N
        if (a, b, c, d) == (1, 0, 0, 1):
            return p
    return -1

if __name__ == "__main__":
    num_l1 = benettin_lyapunov()
    diff = abs(num_l1 - EXACT_L1)
    assert diff < 1e-4, f"Lyapunov mismatch: {diff}"
    periods = {N: discrete_period(N) for N in [16, 32, 64, 100, 128]}
    print(f"ARNOLD CAT PASS | exact_l1={EXACT_L1:.8f} num_l1={num_l1:.8f} diff={diff:.2e} | periods={periods}")
