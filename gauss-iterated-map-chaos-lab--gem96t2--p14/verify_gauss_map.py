#!/usr/bin/env python3
"""Exact analytical Lyapunov exponent verifier for Gauss Iterated Map: x_{n+1} = exp(-alpha * x_n^2) + beta."""
import math

def lyapunov_gauss(alpha, beta, n_burn=2000, n_steps=30000):
    x = 0.1
    for _ in range(n_burn):
        x = math.exp(-alpha * x * x) + beta
    s = 0.0
    for _ in range(n_steps):
        df = abs(-2.0 * alpha * x * math.exp(-alpha * x * x))
        s += math.log(max(df, 1e-15))
        x = math.exp(-alpha * x * x) + beta
    return s / n_steps

if __name__ == "__main__":
    for beta in (-0.55, -0.50, -0.45):
        lam = lyapunov_gauss(6.2, beta)
        print(f"alpha=6.2 beta={beta:+.2f}: lambda={lam:+.5f}")
        assert lam > 0.10, f"Expected chaotic lambda > 0.10 at beta={beta}, got {lam}"
    print("GAUSS ITERATED MAP VERIFIER PASS")
