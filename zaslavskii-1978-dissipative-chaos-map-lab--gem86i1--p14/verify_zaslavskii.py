#!/usr/bin/env python3
"""Jacobian Benettin LLE verifier for Zaslavskii (1978) 2D dissipative chaotic map."""
import math


def zaslavskii_step(x, y, nu=400.0 / 3.0, r=3.0, eps=0.3):
    mu = (1.0 - math.exp(-r)) / r
    xn = (x + nu * (1.0 + mu * y) + eps * nu * mu * math.cos(2.0 * math.pi * x)) % 1.0
    yn = math.exp(-r) * (y + eps * math.cos(2.0 * math.pi * x))
    return xn, yn


def lle_zaslavskii(eps=0.3, nu=400.0 / 3.0, r=3.0, warmup=1000, steps=20000):
    mu = (1.0 - math.exp(-r)) / r
    er = math.exp(-r)
    x, y = 0.1, 0.1
    for _ in range(warmup):
        x, y = zaslavskii_step(x, y, nu, r, eps)
    vx, vy = 1.0, 0.0
    acc = 0.0
    max_y = 0.0
    for _ in range(steps):
        s2p = math.sin(2.0 * math.pi * x)
        # Exact Jacobian J of (xn, yn) w.r.t. (x, y)
        j11 = 1.0 - 2.0 * math.pi * eps * nu * mu * s2p
        j12 = nu * mu
        j21 = -2.0 * math.pi * er * eps * s2p
        j22 = er
        det_j = j11 * j22 - j12 * j21
        assert abs(det_j - er) < 1e-12, f"Jacobian det mismatch: {det_j} vs {er}"
        nvx = j11 * vx + j12 * vy
        nvy = j21 * vx + j22 * vy
        norm = math.hypot(nvx, nvy)
        if norm <= 0.0:
            raise RuntimeError("Degenerate tangent vector norm == 0")
        acc += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        x, y = zaslavskii_step(x, y, nu, r, eps)
        max_y = max(max_y, abs(y))
    return acc / steps, max_y


if __name__ == "__main__":
    for eps in (0.25, 0.30, 0.35):
        lle, my = lle_zaslavskii(eps=eps)
        print(f"Zaslavskii eps={eps:.2f}: λ1={lle:+.5f}, max|y|={my:.4f}, det(J)=exp(-3) verified")
        assert lle > 0.5 and my < 1.0
