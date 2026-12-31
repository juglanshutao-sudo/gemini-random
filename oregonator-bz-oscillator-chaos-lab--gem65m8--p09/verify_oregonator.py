#!/usr/bin/env python3
"""Field-Körös-Noyes (1974) dimensionless 3D Oregonator B-Z chemical oscillator RK4 verifier."""
import math

def deriv(u, v, w, eps=0.04, eps_p=0.01, q=0.002, f=1.0):
    du = (q * v - u * v + u * (1.0 - u)) / eps
    dv = (-q * v - u * v + f * w) / eps_p
    dw = u - w
    return du, dv, dw

def run_oregonator(f_param: float, steps=12000, dt=0.002):
    u, v, w = 0.2, 0.2, 0.2
    u_min, u_max = 1e9, -1e9
    for i in range(steps):
        k1 = deriv(u, v, w, f=f_param)
        k2 = deriv(u + 0.5 * dt * k1[0], v + 0.5 * dt * k1[1], w + 0.5 * dt * k1[2], f=f_param)
        k3 = deriv(u + 0.5 * dt * k2[0], v + 0.5 * dt * k2[1], w + 0.5 * dt * k2[2], f=f_param)
        k4 = deriv(u + dt * k3[0], v + dt * k3[1], w + dt * k3[2], f=f_param)
        u += dt * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6.0
        v += dt * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6.0
        w += dt * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]) / 6.0
        assert math.isfinite(u) and math.isfinite(v) and math.isfinite(w) and u > 0 and v > 0 and w > 0
        if i >= 4000:
            u_min = min(u_min, u)
            u_max = max(u_max, u)
    return u_min, u_max

if __name__ == "__main__":
    for f_val in (0.8, 1.0, 1.4):
        umin, umax = run_oregonator(f_val)
        amp = umax - umin
        print(f"Oregonator f={f_val}: u_min={umin:.5f} u_max={umax:.5f} amp={amp:.5f}")
        assert amp > 0.3, f"Expected sustained limit-cycle oscillation at f={f_val}"
    print("OREGONATOR VERIFIER PASS")
