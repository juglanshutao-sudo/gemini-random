#!/usr/bin/env python3
"""FitzHugh-Nagumo (1961) ODE RK4 limit-cycle & Jacobian eigenvalue verifier."""
import math

def fhn_rhs(v, w, I, a=0.7, b=0.8, tau=12.5):
    return v - (v ** 3) / 3.0 - w + I, (v + a - b * w) / tau

def find_eq(I, a=0.7, b=0.8):
    # Solve v - v^3/3 - (v + a)/b + I = 0 via Newton
    v = 0.0
    for _ in range(50):
        f = v - (v ** 3) / 3.0 - (v + a) / b + I
        df = 1.0 - v * v - 1.0 / b
        v -= f / df
    w = (v + a) / b
    return v, w

def verify_preset(I, a=0.7, b=0.8, tau=12.5):
    ve, we = find_eq(I, a, b)
    tr = (1.0 - ve * ve) - b / tau
    det = (1.0 - b * (1.0 - ve * ve)) / tau
    v, w = -1.0, -0.5
    dt = 0.05
    vmin, vmax = 1e9, -1e9
    for step in range(8000):
        k1 = fhn_rhs(v, w, I, a, b, tau)
        k2 = fhn_rhs(v + 0.5*dt*k1[0], w + 0.5*dt*k1[1], I, a, b, tau)
        k3 = fhn_rhs(v + 0.5*dt*k2[0], w + 0.5*dt*k2[1], I, a, b, tau)
        k4 = fhn_rhs(v + dt*k3[0], w + dt*k3[1], I, a, b, tau)
        v += dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0
        w += dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0
        if step >= 4000:
            vmin = min(vmin, v); vmax = max(vmax, v)
    amp = vmax - vmin
    regime = "limit_cycle" if amp > 0.5 else "stable_eq"
    print(f"I={I:.2f}: eq=({ve:.4f},{we:.4f}) tr={tr:+.4f} det={det:.4f} amp={amp:.4f} regime={regime}")
    return regime

if __name__ == "__main__":
    assert verify_preset(0.0) == "stable_eq"
    assert verify_preset(0.5) == "limit_cycle"
    assert verify_preset(1.0) == "limit_cycle"
    print("FHN VERIFIER PASS")
