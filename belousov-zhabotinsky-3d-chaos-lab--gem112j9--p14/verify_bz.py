#!/usr/bin/env python3
"""
Verified Benettin maximal Lyapunov exponent & mass-action positivity check for
Willamowski-Rössler (1980) 3D Belousov-Zhabotinsky-class chemical chaos ODE:
    dx/dt = k1*x - k_1*x^2 - k2*x*y + k_2*y^2 - k4*x*z + k_4*z^2
    dy/dt = k2*x*y - k_2*y^2 - k3*y + k_3
    dz/dt = -k4*x*z + k_4*z^2 + k5*z - k_5*z^2
"""
import math

def wr_rhs(state, k5=16.5):
    x, y, z = state
    k1, k_1 = 30.0, 0.25
    k2, k_2 = 1.0, 1e-4
    k3, k_3 = 10.0, 1e-3
    k4, k_4 = 1.0, 1e-4
    k_5 = 0.5
    dx = k1 * x - k_1 * x * x - k2 * x * y + k_2 * y * y - k4 * x * z + k_4 * z * z
    dy = k2 * x * y - k_2 * y * y - k3 * y + k_3
    dz = -k4 * x * z + k_4 * z * z + k5 * z - k_5 * z * z
    return [dx, dy, dz]

def rk4_step(s, dt, k5):
    k1 = wr_rhs(s, k5)
    k2 = wr_rhs([s[i] + 0.5 * dt * k1[i] for i in range(3)], k5)
    k3 = wr_rhs([s[i] + 0.5 * dt * k2[i] for i in range(3)], k5)
    k4 = wr_rhs([s[i] + dt * k3[i] for i in range(3)], k5)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def benettin_lyapunov(k5, dt=0.002, warmup=5000, steps=20000):
    y = [10.0, 5.0, 5.0]
    for _ in range(warmup):
        y = rk4_step(y, dt, k5)
        assert all(math.isfinite(v) and v >= 0.0 for v in y), "Non-physical concentration"
    eps = 1e-7
    p = [y[0] + eps, y[1], y[2]]
    s_lyap = 0.0
    max_r = 0.0
    min_c = float("inf")
    for _ in range(steps):
        y = rk4_step(y, dt, k5)
        p = rk4_step(p, dt, k5)
        min_c = min(min_c, y[0], y[1], y[2])
        r = math.sqrt(sum(v * v for v in y))
        if r > max_r:
            max_r = r
        d = math.sqrt(sum((p[i] - y[i]) ** 2 for i in range(3)))
        s_lyap += math.log(d / eps)
        p = [y[i] + eps * (p[i] - y[i]) / d for i in range(3)]
    return s_lyap / (steps * dt), max_r, min_c

def main():
    presets = [
        ("Canonical Chaotic (k5=16.5)", 16.5, "chaotic"),
        ("Onset Chaotic (k5=16.2)", 16.2, "chaotic"),
        ("Post-Crisis Fixed Point (k5=16.8)", 16.8, "stable"),
    ]
    for name, k5, mode in presets:
        l1, mr, mc = benettin_lyapunov(k5)
        print(f"{name}: lambda1={l1:+.5f}, maxR={mr:.3f}, minConc={mc:.4e}")
        assert mc >= 0.0 and mr < 120.0
        if mode == "chaotic":
            assert l1 > 0.02, f"Expected chaotic regime for {name}, got {l1}"
        else:
            assert l1 < -0.5, f"Expected post-crisis stable regime for {name}, got {l1}"
    print("ALL WILLAMOWSKI-ROSSLER BZ 3D CHAOS CHECKS PASSED")

if __name__ == "__main__":
    main()
