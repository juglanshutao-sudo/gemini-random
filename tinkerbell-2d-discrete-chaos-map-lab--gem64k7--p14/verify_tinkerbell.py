#!/usr/bin/env python3
"""Jacobian QR Lyapunov spectrum verifier for Tinkerbell 2D Discrete Chaotic Map:
x_{n+1} = x_n^2 - y_n^2 + a*x_n + b*y_n
y_{n+1} = 2*x_n*y_n + c*x_n + d*y_n"""
import math


def lyapunov_spectrum(a, b, c, d, warm=2000, steps=40000):
    x, y = -0.72, -0.64
    for _ in range(warm):
        x, y = x * x - y * y + a * x + b * y, 2 * x * y + c * x + d * y
    # Orthonormal basis Q = [[q00, q01], [q10, q11]]
    q00, q10 = 1.0, 0.0
    q01, q11 = 0.0, 1.0
    s1 = s2 = 0.0
    max_r = 0.0
    for _ in range(steps):
        j00, j01 = 2 * x + a, -2 * y + b
        j10, j11 = 2 * y + c, 2 * x + d
        v00, v10 = j00 * q00 + j01 * q10, j10 * q00 + j11 * q10
        v01, v11 = j00 * q01 + j01 * q11, j10 * q01 + j11 * q11
        r11 = math.hypot(v00, v10)
        q00, q10 = v00 / r11, v10 / r11
        dot = q00 * v01 + q10 * v11
        u01, u11 = v01 - dot * q00, v11 - dot * q10
        r22 = math.hypot(u01, u11)
        q01, q11 = u01 / r22, u11 / r22
        s1 += math.log(r11)
        s2 += math.log(r22)
        x, y = x * x - y * y + a * x + b * y, 2 * x * y + c * x + d * y
        max_r = max(max_r, math.hypot(x, y))
    return s1 / steps, s2 / steps, max_r


if __name__ == "__main__":
    presets = [
        ("classic", 0.9, -0.6013, 2.0, 0.50),
        ("variant1", 0.89, -0.6013, 2.0, 0.50),
        ("variant2", 0.9, -0.6013, 2.0, 0.48),
    ]
    for name, a, b, c, d in presets:
        l1, l2, mr = lyapunov_spectrum(a, b, c, d)
        print(f"{name} (a={a},d={d}) | lambda1={l1:+.5f}, lambda2={l2:+.5f}, sum={l1+l2:+.5f} | maxR={mr:.3f}")
        assert l1 > 0.05 and (l1 + l2) < 0 and mr < 5.0
    print("TINKERBELL VERIFIER PASS")
