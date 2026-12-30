#!/usr/bin/env python3
import math

def f(s, alpha, gamma):
    x, y, z = s
    return [y * (z - 1.0 + x * x) + gamma * x, x * (3.0 * z + 1.0 - x * x) + gamma * y, -2.0 * z * (alpha + x * y)]

def rk4(s, dt, alpha, gamma):
    k1 = f(s, alpha, gamma)
    k2 = f([s[i] + 0.5 * dt * k1[i] for i in range(3)], alpha, gamma)
    k3 = f([s[i] + 0.5 * dt * k2[i] for i in range(3)], alpha, gamma)
    k4 = f([s[i] + dt * k3[i] for i in range(3)], alpha, gamma)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def simulate(alpha, gamma, dt=0.005, trans=2000, steps=6000):
    s = [-1.0, 0.0, 0.5]
    p = [-1.0 + 1e-6, 0.0, 0.5]
    max_r = 0.0; sum_log = 0.0; n = 0
    for i in range(trans + steps):
        s = rk4(s, dt, alpha, gamma)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if not math.isfinite(r) or r > 50.0:
            return False, 0.0, r
        if i == trans - 1:
            p = [s[0] + 1e-6, s[1], s[2]]
        elif i >= trans:
            p = rk4(p, dt, alpha, gamma)
            max_r = max(max_r, r)
            d = math.sqrt(sum((p[j] - s[j])**2 for j in range(3)))
            if d > 1e-12:
                sum_log += math.log(d / 1e-6)
                n += 1
                p = [s[j] + (p[j] - s[j]) * (1e-6 / d) for j in range(3)]
    return True, sum_log / (n * dt), max_r

if __name__ == "__main__":
    ok, lam, mr = simulate(0.14, 0.10)
    assert ok and lam > 0.05, f"Default RF failed: ok={ok}, lam={lam}"
    print(f"Default RF (alpha=0.14, gamma=0.10): bounded={ok}, lambda1={lam:.4f}, max_r={mr:.2f}")
    grid_ok = 0
    for i in range(5):
        for j in range(5):
            al = round(0.12 + 0.01 * i, 3)
            ga = round(0.08 + 0.01 * j, 3)
            b, _, _ = simulate(al, ga, steps=3000)
            if b: grid_ok += 1
    assert grid_ok == 25, f"Expected 25/25 bounded, got {grid_ok}/25"
    print(f"Rabinovich-Fabrikant 5x5 grid boundedness: {grid_ok}/25 VERIFIED")
