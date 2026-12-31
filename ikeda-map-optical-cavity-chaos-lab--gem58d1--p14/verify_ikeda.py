#!/usr/bin/env python3
"""Exact 2D QR Lyapunov Spectrum verifier for Ikeda Optical Cavity Map (1979)."""
import math

def lyapunov_ikeda(u, n_trans=5000, n_steps=40000):
    x, y = 0.1, 0.1
    for _ in range(n_trans):
        t = 0.4 - 6.0 / (1.0 + x * x + y * y)
        ct, st = math.cos(t), math.sin(t)
        x, y = 1.0 + u * (x * ct - y * st), u * (x * st + y * ct)
    q1x, q1y, q2x, q2y = 1.0, 0.0, 0.0, 1.0
    s1 = s2 = max_r = 0.0
    for _ in range(n_steps):
        d = 1.0 + x * x + y * y
        t = 0.4 - 6.0 / d
        ct, st = math.cos(t), math.sin(t)
        dt_dx, dt_dy = 12.0 * x / (d * d), 12.0 * y / (d * d)
        a_term, b_term = -x * st - y * ct, x * ct - y * st
        j11, j12 = u * (ct + a_term * dt_dx), u * (-st + a_term * dt_dy)
        j21, j22 = u * (st + b_term * dt_dx), u * (ct + b_term * dt_dy)
        v1x, v1y = j11 * q1x + j12 * q1y, j21 * q1x + j22 * q1y
        v2x, v2y = j11 * q2x + j12 * q2y, j21 * q2x + j22 * q2y
        r11 = math.hypot(v1x, v1y)
        q1x, q1y = v1x / r11, v1y / r11
        proj = v2x * q1x + v2y * q1y
        u2x, u2y = v2x - proj * q1x, v2y - proj * q1y
        r22 = math.hypot(u2x, u2y)
        q2x, q2y = u2x / r22, u2y / r22
        s1 += math.log(r11); s2 += math.log(r22)
        x, y = 1.0 + u * b_term, u * (x * st + y * ct)
        max_r = max(max_r, math.hypot(x, y))
    l1, l2 = s1 / n_steps, s2 / n_steps
    return l1, l2, max_r, abs((l1 + l2) - 2.0 * math.log(u))

if __name__ == "__main__":
    for u in (0.88, 0.90, 0.89):
        l1, l2, mr, err = lyapunov_ikeda(u)
        assert l1 > 0 and err < 1e-12
        print(f"IKEDA u={u:.2f}: lambda1={l1:+.5f}, lambda2={l2:+.5f}, sum_err={err:.2e}, maxR={mr:.4f}")
