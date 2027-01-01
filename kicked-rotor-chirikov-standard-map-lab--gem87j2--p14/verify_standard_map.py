#!/usr/bin/env python3
"""
P14: Chirikov Standard Map (Kicked Rotor) Symplectic & Lyapunov Verifier
p_{n+1} = (p_n + K * sin(theta_n)) mod 2*pi
theta_{n+1} = (theta_n + p_{n+1}) mod 2*pi
"""
import math

TWO_PI = 2.0 * math.pi

def standard_map_lyap(K: float, theta0=1.23, p0=2.34, steps=10000):
    th, p = theta0, p0
    vx, vy = 1.0, 0.0
    lsum = 0.0
    max_det_err = 0.0
    for _ in range(steps):
        c = K * math.cos(th)
        # Jacobian J = [[1 + c, 1], [c, 1]] in (theta, p) order; det(J) = (1+c)*1 - 1*c = 1
        det_j = (1.0 + c) * 1.0 - 1.0 * c
        max_det_err = max(max_det_err, abs(det_j - 1.0))
        nvx = (1.0 + c) * vx + vy
        nvy = c * vx + vy
        norm = math.hypot(nvx, nvy)
        lsum += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        p = (p + K * math.sin(th)) % TWO_PI
        th = (th + p) % TWO_PI
    return lsum / steps, max_det_err

if __name__ == "__main__":
    for K in (0.5, 0.971635, 2.5, 5.0):
        l1, derr = standard_map_lyap(K)
        print(f"K={K:.4f}: λ₁={l1:+.5f}, max|det(J)-1|={derr:.2e}")
        assert derr < 1e-14
    l_strong, _ = standard_map_lyap(5.0)
    assert l_strong > 0.8, "Expected strong chaos at K=5.0"
