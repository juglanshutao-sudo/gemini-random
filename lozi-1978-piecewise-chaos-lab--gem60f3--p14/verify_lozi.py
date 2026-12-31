#!/usr/bin/env python3
"""Verify Lozi (1978) 2D piecewise-linear chaotic map: x_{n+1} = 1 - a*|x_n| + y_n, y_{n+1} = b*x_n."""
import math

def lozi_lyapunov(a=1.7, b=0.5, warmup=2000, steps=40000):
    x, y = 0.1, 0.1
    for _ in range(warmup):
        x, y = 1.0 - a * abs(x) + y, b * x
    vx, vy = 1.0, 0.0
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        sgn = 1.0 if x >= 0 else -1.0
        # Exact Jacobian: [[-a*sgn, 1], [b, 0]]
        nvx = -a * sgn * vx + vy
        nvy = b * vx
        norm = math.hypot(nvx, nvy)
        lyap_sum += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        x, y = 1.0 - a * abs(x) + y, b * x
        max_r = max(max_r, math.hypot(x, y))
    return lyap_sum / steps, max_r

if __name__ == "__main__":
    for a, b in [(1.7, 0.5), (1.6, 0.5), (1.8, 0.4)]:
        l1, mr = lozi_lyapunov(a, b)
        print(f"Lozi a={a}, b={b}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.30 and mr < 5.0
