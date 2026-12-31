#!/usr/bin/env python3
"""P14: Tinkerbell 2D Quadratic Chaotic Map Lyapunov Verifier."""
import math

def tinkerbell_lyapunov(a=0.9, b=-0.6013, c=2.0, d=0.50, n_trans=2000, n_steps=40000):
    x, y = -0.72, -0.64
    for _ in range(n_trans):
        x, y = x * x - y * y + a * x + b * y, 2.0 * x * y + c * x + d * y
    vx, vy = 1.0, 0.0
    s_lyap = 0.0
    max_r = 0.0
    for _ in range(n_steps):
        # J = [[2x+a, -2y+b], [2y+c, 2x+d]]
        nvx = (2.0 * x + a) * vx + (-2.0 * y + b) * vy
        nvy = (2.0 * y + c) * vx + (2.0 * x + d) * vy
        norm = math.hypot(nvx, nvy)
        s_lyap += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        x, y = x * x - y * y + a * x + b * y, 2.0 * x * y + c * x + d * y
        max_r = max(max_r, math.hypot(x, y))
    return s_lyap / n_steps, max_r

if __name__ == "__main__":
    for label, a, b, c, d in [("classic", 0.9, -0.6013, 2.0, 0.50), ("a=0.88", 0.88, -0.6013, 2.0, 0.50), ("d=0.48", 0.9, -0.6013, 2.0, 0.48)]:
        l1, mr = tinkerbell_lyapunov(a, b, c, d)
        assert l1 > 0.05 and mr < 5.0
        print(f"Tinkerbell ({label}): lambda1={l1:+.5f}, maxR={mr:.4f}")
