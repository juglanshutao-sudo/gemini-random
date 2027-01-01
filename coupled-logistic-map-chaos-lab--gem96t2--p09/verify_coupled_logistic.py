#!/usr/bin/env python3
"""Exact 2x2 QR Lyapunov spectrum verifier for Kaneko (1984) Coupled Logistic Map."""
import math


def step(x, y, r, eps):
    fx = r * x * (1.0 - x)
    fy = r * y * (1.0 - y)
    return (1.0 - eps) * fx + eps * fy, (1.0 - eps) * fy + eps * fx


def lyapunov_spectrum(r, eps, n_burn=2000, n_steps=20000):
    x, y = 0.23, 0.71
    for _ in range(n_burn):
        x, y = step(x, y, r, eps)
    q1x, q1y = 1.0, 0.0
    q2x, q2y = 0.0, 1.0
    s1 = s2 = 0.0
    for _ in range(n_steps):
        dfx = r * (1.0 - 2.0 * x)
        dfy = r * (1.0 - 2.0 * y)
        j00, j01 = (1.0 - eps) * dfx, eps * dfy
        j10, j11 = eps * dfx, (1.0 - eps) * dfy
        v1x, v1y = j00 * q1x + j01 * q1y, j10 * q1x + j11 * q1y
        v2x, v2y = j00 * q2x + j01 * q2y, j10 * q2x + j11 * q2y
        n1 = math.hypot(v1x, v1y)
        q1x, q1y = v1x / n1, v1y / n1
        proj = v2x * q1x + v2y * q1y
        u2x, u2y = v2x - proj * q1x, v2y - proj * q1y
        n2 = math.hypot(u2x, u2y)
        q2x, q2y = u2x / n2, u2y / n2
        s1 += math.log(n1)
        s2 += math.log(n2)
        x, y = step(x, y, r, eps)
        assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0
    return s1 / n_steps, s2 / n_steps


if __name__ == "__main__":
    for r, eps in [(3.95, 0.05), (3.96, 0.08), (3.98, 0.10)]:
        l1, l2 = lyapunov_spectrum(r, eps)
        print(f"r={r:.2f} eps={eps:.2f}: lambda1={l1:+.5f}, lambda2={l2:+.5f}")
        assert l1 > 0.25 and l2 > 0.10, f"Expected hyperchaotic (l1>0.25, l2>0.10), got ({l1}, {l2})"
    print("COUPLED LOGISTIC MAP VERIFIER PASS")
