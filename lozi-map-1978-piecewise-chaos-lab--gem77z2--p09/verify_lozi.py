#!/usr/bin/env python3
"""P09: Lozi Map (1978) Jacobian QR Lyapunov Exponent Verifier."""
import math

def lozi_lyapunov(a=1.7, b=0.5, n_trans=2000, n_steps=40000):
    x, y = 0.1, 0.1
    for _ in range(n_trans):
        x, y = 1.0 - a * abs(x) + y, b * x
    # Tangent vector for largest Lyapunov exponent
    vx, vy = 1.0, 0.0
    s_lyap = 0.0
    max_r = 0.0
    for _ in range(n_steps):
        sgn = 1.0 if x >= 0.0 else -1.0
        # J = [[-a*sgn, 1], [b, 0]]
        nvx = -a * sgn * vx + vy
        nvy = b * vx
        norm = math.hypot(nvx, nvy)
        s_lyap += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        x, y = 1.0 - a * abs(x) + y, b * x
        max_r = max(max_r, math.hypot(x, y))
    return s_lyap / n_steps, max_r

if __name__ == "__main__":
    for a, b in [(1.4, 0.3), (1.6, 0.5), (1.7, 0.5)]:
        l1, mr = lozi_lyapunov(a, b)
        assert l1 > 0.1 and mr < 5.0
        print(f"Lozi a={a} b={b}: lambda1={l1:+.5f}, maxR={mr:.4f}")
