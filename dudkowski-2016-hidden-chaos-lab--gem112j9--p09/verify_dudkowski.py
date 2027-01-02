#!/usr/bin/env python3
"""
Verified Benettin maximal Lyapunov exponent & no-equilibrium check for
Dudkowski et al. (2016, Physics Reports 637, Table 1 / Wei 2011)
zero-equilibrium hidden chaotic attractor:
    dx/dt = -y
    dy/dt = x + z
    dz/dt = a*y^2 + x*z - b   (b > 0 => no real equilibrium: y=0, z=-x => -x^2 - b = 0)
"""
import math

def dudkowski_wei(state, a=2.0, b=0.35):
    x, y, z = state
    return [-y, x + z, a * y * y + x * z - b]

def rk4_step(f, s, dt, a, b):
    k1 = f(s, a, b)
    k2 = f([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, b)
    k3 = f([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, b)
    k4 = f([s[i] + dt * k3[i] for i in range(3)], a, b)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def benettin_lyapunov(a=2.0, b=0.35, dt=0.01, warmup=5000, steps=20000):
    assert b > 0.0, "b must be > 0 to guarantee zero real equilibria (-x^2 - b = 0)"
    y = [-1.6, 0.82, 1.9]
    for _ in range(warmup):
        y = rk4_step(dudkowski_wei, y, dt, a, b)
        assert all(math.isfinite(v) and abs(v) < 1e3 for v in y), "Diverged during warmup"
    eps = 1e-7
    p = [y[0] + eps, y[1], y[2]]
    s_lyap = 0.0
    max_r = 0.0
    for _ in range(steps):
        y = rk4_step(dudkowski_wei, y, dt, a, b)
        p = rk4_step(dudkowski_wei, p, dt, a, b)
        r = math.sqrt(sum(v * v for v in y))
        if r > max_r:
            max_r = r
        d = math.sqrt(sum((p[i] - y[i]) ** 2 for i in range(3)))
        assert d > 0 and math.isfinite(d), "Invalid perturbation norm"
        s_lyap += math.log(d / eps)
        p = [y[i] + eps * (p[i] - y[i]) / d for i in range(3)]
    return s_lyap / (steps * dt), max_r

def main():
    presets = [
        ("Canonical Hidden (a=2.0, b=0.35)", 2.0, 0.35),
        ("Lower Forcing (a=2.0, b=0.30)", 2.0, 0.30),
        ("Upper Forcing (a=2.0, b=0.40)", 2.0, 0.40),
    ]
    for name, a, b in presets:
        l1, mr = benettin_lyapunov(a, b)
        print(f"{name}: lambda1={l1:+.5f}, maxR={mr:.3f}, equilibria=0")
        assert l1 > 0.05 and mr < 10.0, f"Preset failed chaos/boundedness: {name}"
    print("ALL DUDKOWSKI-2016 HIDDEN ATTRACTOR CHECKS PASSED")

if __name__ == "__main__":
    main()
