#!/usr/bin/env python3
"""Verifier for Holmes (1979) Discrete Duffing Chaotic Map (P14, gem90m5)."""
import math

def lyapunov_duffing(a: float, b: float = 0.2, steps: int = 12000, burn: int = 1000):
    x, y = 0.1, 0.1
    vx, vy = 1.0, 0.0
    acc = 0.0
    max_r = 0.0
    for i in range(steps + burn):
        # Tangent map: J = [[0, 1], [-b, a - 3 y^2]]
        nvx = vy
        nvy = -b * vx + (a - 3.0 * y * y) * vy
        nx = y
        ny = -b * x + a * y - y * y * y
        x, y = nx, ny
        norm = math.hypot(nvx, nvy)
        vx, vy = nvx / norm, nvy / norm
        if i >= burn:
            acc += math.log(norm)
            max_r = max(max_r, math.hypot(x, y))
    return acc / steps, max_r

if __name__ == "__main__":
    for a in (2.68, 2.72, 2.75):
        lam1, max_r = lyapunov_duffing(a)
        print(f"a={a:.2f}, b=0.20: lam1={lam1:+.5f}, maxR={max_r:.4f}")
        assert lam1 > 0.1 and max_r < 5.0
