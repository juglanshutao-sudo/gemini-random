#!/usr/bin/env python3
"""Verify Willamowski-Rössler (1980) mass-action chemical chaos system via RK4 + Benettin Lyapunov."""
import math

def wr_deriv(s, k1=30.0):
    x, y, z = s
    k_1, k2, k_2, k3, k_3, k4, k_4, k5, k_5 = 0.25, 1.0, 1e-4, 10.0, 1e-3, 1.0, 1e-3, 16.5, 0.5
    dx = k1 * x - k_1 * x * x - k2 * x * y + k_2 * y * y - k4 * x * z + k_4
    dy = k2 * x * y - k_2 * y * y - k3 * y + k_3
    dz = -k4 * x * z + k_4 + k5 * z - k_5 * z * z
    return (dx, dy, dz)

def rk4_step(s, dt, k1):
    d1 = wr_deriv(s, k1)
    s2 = (s[0] + 0.5 * dt * d1[0], s[1] + 0.5 * dt * d1[1], s[2] + 0.5 * dt * d1[2])
    d2 = wr_deriv(s2, k1)
    s3 = (s[0] + 0.5 * dt * d2[0], s[1] + 0.5 * dt * d2[1], s[2] + 0.5 * dt * d2[2])
    d3 = wr_deriv(s3, k1)
    s4 = (s[0] + dt * d3[0], s[1] + dt * d3[1], s[2] + dt * d3[2])
    d4 = wr_deriv(s4, k1)
    return (
        s[0] + (dt / 6.0) * (d1[0] + 2 * d2[0] + 2 * d3[0] + d4[0]),
        s[1] + (dt / 6.0) * (d1[1] + 2 * d2[1] + 2 * d3[1] + d4[1]),
        s[2] + (dt / 6.0) * (d1[2] + 2 * d2[2] + 2 * d3[2] + d4[2]),
    )

def benettin_lyapunov(k1=30.0, dt=0.002, n_trans=8000, n_steps=25000):
    s = (10.0, 10.0, 10.0)
    for _ in range(n_trans):
        s = rk4_step(s, dt, k1)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    min_c = 1e9
    for _ in range(n_steps):
        s = rk4_step(s, dt, k1)
        sp = rk4_step(sp, dt, k1)
        dx, dy, dz = sp[0] - s[0], sp[1] - s[1], sp[2] - s[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        acc += math.log(dist / eps)
        sp = (s[0] + eps * dx / dist, s[1] + eps * dy / dist, s[2] + eps * dz / dist)
        max_r = max(max_r, math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2]))
        min_c = min(min_c, s[0], s[1], s[2])
    return acc / (n_steps * dt), max_r, min_c

if __name__ == "__main__":
    for k1 in (29.8, 30.0, 30.2):
        l1, mr, mc = benettin_lyapunov(k1=k1)
        assert l1 > 0.1 and mc > 0.0 and mr < 200.0, f"Unexpected WR result at k1={k1}: l1={l1}, mr={mr}, mc={mc}"
        print(f"Willamowski-Rossler k1={k1}: lambda1={l1:+.5f}, maxR={mr:.3f}, minConc={mc:.5f}")
