#!/usr/bin/env python3
"""Verifier for Kaplan-Yorke (1979) Chaotic Map & Fractal Dimension (P09, gem90m5)."""
import math

MOD = 1_000_000_007  # prime modulus prevents binary floating-point collapse of 2x mod 1

def simulate(alpha: float, steps: int = 8000):
    num = 123456789
    y = 0.1
    max_y = 0.0
    for _ in range(steps):
        x = num / MOD
        num = (2 * num) % MOD
        y = alpha * y + math.cos(4.0 * math.pi * x)
        if abs(y) > max_y:
            max_y = abs(y)
    lam1 = math.log(2.0)
    lam2 = math.log(alpha)
    d_ky = 1.0 + lam1 / abs(lam2)
    return lam1, lam2, d_ky, max_y

if __name__ == "__main__":
    for alpha in (0.20, 0.35, 0.50):
        l1, l2, dky, my = simulate(alpha)
        print(f"alpha={alpha:.2f}: lam1={l1:.5f}, lam2={l2:.5f}, D_KY={dky:.5f}, max|y|={my:.4f}")
        assert l1 > 0 and l2 < 0 and 1.0 < dky <= 2.0 and my < 1.0 / (1.0 - alpha) + 1e-6
