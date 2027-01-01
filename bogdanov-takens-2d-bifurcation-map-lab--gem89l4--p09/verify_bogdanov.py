#!/usr/bin/env python3
"""Numerical verifier for 2D Bogdanov-Takens discrete map (k=1.44, mu=-0.1)."""
import math

def step_bogdanov(x, y, eps, k=1.44, mu=-0.1):
    y_next = y + eps * y + k * x * (x - 1.0) + mu * x * y
    x_next = x + y_next
    return x_next, y_next

def benettin_lyapunov(eps, k=1.44, mu=-0.1, transient=2000, steps=12000):
    x, y = 0.05, 0.02
    for _ in range(transient):
        x, y = step_bogdanov(x, y, eps, k, mu)
        if abs(x) > 50 or abs(y) > 50:
            return float("nan"), float("inf")
    vx, vy = 1.0, 0.0
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        # Jacobian of (x_next, y_next) wrt (x, y)
        # dy_next/dx = k*(2x-1) + mu*y, dy_next/dy = 1 + eps + mu*x
        # dx_next/dx = 1 + dy_next/dx, dx_next/dy = dy_next/dy
        j21 = k * (2.0 * x - 1.0) + mu * y
        j22 = 1.0 + eps + mu * x
        j11 = 1.0 + j21
        j12 = j22
        nvx = j11 * vx + j12 * vy
        nvy = j21 * vx + j22 * vy
        norm = math.hypot(nvx, nvy)
        if norm == 0.0 or not math.isfinite(norm):
            return float("nan"), float("inf")
        lyap_sum += math.log(norm)
        vx, vy = nvx / norm, nvy / norm
        x, y = step_bogdanov(x, y, eps, k, mu)
        r = math.hypot(x, y)
        if r > max_r:
            max_r = r
        if r > 50:
            return float("nan"), float("inf")
    return lyap_sum / steps, max_r

PRESETS = [
    ("Stable Focus", -0.0050, 1.44, -0.1),
    ("Hopf Invariant Circle", 0.0025, 1.44, -0.1),
    ("Torus Breakdown", 0.0055, 1.44, -0.1),
]

if __name__ == "__main__":
    results = []
    for name, eps, k, mu in PRESETS:
        l1, max_r = benettin_lyapunov(eps, k, mu)
        assert math.isfinite(l1) and max_r < 2.0, f"{name} diverged: l1={l1}, max_r={max_r}"
        results.append((name, eps, l1, max_r))
        print(f"PASS {name}: eps={eps:+.4f}, lambda1={l1:+.5f}, maxR={max_r:.4f}")
    assert results[0][2] < 0 and results[2][2] > 0, "Expected sign flip across Hopf-to-chaos transition"
    print("PASS Bogdanov-Takens transition verified")
