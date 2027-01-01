#!/usr/bin/env python3
"""Verify Generalized Baker's Map 2D dissipative Lyapunov exponents & Kaplan-Yorke dimension (Batch 104 P09)."""
import math

def simulate_bakers(alpha, la, lb, steps=60000):
    x, y = 0.3141592653589793, 0.2718281828459045
    sum_ln_x, sum_ln_y = 0.0, 0.0
    for _ in range(steps):
        if x < alpha:
            x = x / alpha
            y = la * y
            sum_ln_x += math.log(1.0 / alpha)
            sum_ln_y += math.log(la)
        else:
            x = (x - alpha) / (1.0 - alpha)
            y = (1.0 - lb) + lb * y
            sum_ln_x += math.log(1.0 / (1.0 - alpha))
            sum_ln_y += math.log(lb)
    l1 = sum_ln_x / steps
    l2 = sum_ln_y / steps
    d_ky = 1.0 + l1 / abs(l2) if l2 < 0 else 2.0
    return l1, l2, d_ky

def main():
    for alpha, la, lb in [(0.45, 0.35, 0.45), (0.4, 0.3, 0.4), (0.35, 0.2, 0.25)]:
        l1, l2, dky = simulate_bakers(alpha, la, lb)
        exact_l1 = -alpha * math.log(alpha) - (1.0 - alpha) * math.log(1.0 - alpha)
        exact_l2 = alpha * math.log(la) + (1.0 - alpha) * math.log(lb)
        print(f"alpha={alpha}, la={la}, lb={lb}: l1={l1:.5f} (exact {exact_l1:.5f}), l2={l2:.5f} (exact {exact_l2:.5f}), D_KY={dky:.4f}")
        assert abs(l1 - exact_l1) < 0.005
        assert abs(l2 - exact_l2) < 0.005

if __name__ == "__main__":
    main()
