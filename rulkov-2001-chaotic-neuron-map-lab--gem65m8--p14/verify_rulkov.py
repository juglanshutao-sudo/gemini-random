#!/usr/bin/env python3
"""Rulkov (2001) 2D Chaotic Bursting Neuron Map & Jacobian QR Lyapunov Exponent Verifier."""
import math

def lyapunov_rulkov(alpha: float, mu: float = 0.001, sigma: float = -0.1, burn=2000, steps=15000):
    x, y = -1.0, -3.0
    vx, vy = 1.0, 0.0
    lyap = 0.0
    xmin, xmax = 1e9, -1e9
    for i in range(burn + steps):
        denom = 1.0 + x * x
        # Jacobian: [[ -2*alpha*x / (1+x^2)^2, 1 ], [ -mu, 1 ]]
        j11 = -2.0 * alpha * x / (denom * denom)
        j12 = 1.0
        j21 = -mu
        j22 = 1.0
        nvx = j11 * vx + j12 * vy
        nvy = j21 * vx + j22 * vy
        norm = math.hypot(nvx, nvy)
        vx, vy = nvx / norm, nvy / norm
        if i >= burn:
            lyap += math.log(norm)
            xmin = min(xmin, x)
            xmax = max(xmax, x)
        x_next = alpha / denom + y
        y_next = y - mu * (x + 1.0 - sigma)
        x, y = x_next, y_next
        assert math.isfinite(x) and math.isfinite(y)
    return lyap / steps, xmin, xmax

if __name__ == "__main__":
    for alpha in (4.1, 4.3, 4.5):
        l1, xmin, xmax = lyapunov_rulkov(alpha)
        print(f"Rulkov alpha={alpha}: lambda1={l1:+.5f} x_range=[{xmin:.3f}, {xmax:.3f}]")
        assert l1 > 0.05, f"Expected chaotic regime (lambda1 > 0.05) at alpha={alpha}"
    print("RULKOV VERIFIER PASS")
