#!/usr/bin/env python3
"""Exact 2D QR Lyapunov Spectrum verifier for Hénon Map (1976): x'=1-ax^2+y, y'=bx."""
import math

def lyapunov_henon(a, b=0.3, n_trans=5000, n_steps=40000):
    x, y = 0.1, 0.1
    for _ in range(n_trans):
        x, y = 1.0 - a * x * x + y, b * x
    q1x, q1y, q2x, q2y = 1.0, 0.0, 0.0, 1.0
    s1 = s2 = max_r = 0.0
    for _ in range(n_steps):
        j11, j12, j21, j22 = -2.0 * a * x, 1.0, b, 0.0
        v1x, v1y = j11 * q1x + j12 * q1y, j21 * q1x + j22 * q1y
        v2x, v2y = j11 * q2x + j12 * q2y, j21 * q2x + j22 * q2y
        r11 = math.hypot(v1x, v1y)
        q1x, q1y = v1x / r11, v1y / r11
        proj = v2x * q1x + v2y * q1y
        u2x, u2y = v2x - proj * q1x, v2y - proj * q1y
        r22 = math.hypot(u2x, u2y)
        q2x, q2y = u2x / r22, u2y / r22
        s1 += math.log(r11); s2 += math.log(r22)
        x, y = 1.0 - a * x * x + y, b * x
        max_r = max(max_r, math.hypot(x, y))
    l1, l2 = s1 / n_steps, s2 / n_steps
    return l1, l2, max_r, abs((l1 + l2) - math.log(abs(b)))

if __name__ == "__main__":
    for a in (1.35, 1.38, 1.40):
        l1, l2, mr, err = lyapunov_henon(a, 0.3)
        assert l1 > 0 and err < 1e-12
        print(f"HENON a={a:.2f} b=0.30: lambda1={l1:+.5f}, lambda2={l2:+.5f}, sum_err={err:.2e}, maxR={mr:.4f}")
