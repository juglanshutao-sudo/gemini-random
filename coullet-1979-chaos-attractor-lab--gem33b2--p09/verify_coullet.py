#!/usr/bin/env python3
import math

def f(s, a, c):
    x, y, z = s
    return [y, z, a * x - 1.1 * y + c * z - x * x * x]

def rk4(s, dt, a, c):
    k1 = f(s, a, c)
    k2 = f([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, c)
    k3 = f([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, c)
    k4 = f([s[i] + dt * k3[i] for i in range(3)], a, c)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def simulate(a, c, dt=0.01, trans=2000, steps=6000):
    s = [0.1, 0.0, 0.0]
    p = [0.1 + 1e-6, 0.0, 0.0]
    max_r = 0.0; sum_log = 0.0; n = 0
    for i in range(trans + steps):
        s = rk4(s, dt, a, c)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if not math.isfinite(r) or r > 50.0:
            return False, 0.0, r
        if i == trans - 1:
            p = [s[0] + 1e-6, s[1], s[2]]
        elif i >= trans:
            p = rk4(p, dt, a, c)
            max_r = max(max_r, r)
            d = math.sqrt(sum((p[j] - s[j])**2 for j in range(3)))
            if d > 1e-12:
                sum_log += math.log(d / 1e-6)
                n += 1
                p = [s[j] + (p[j] - s[j]) * (1e-6 / d) for j in range(3)]
    return True, sum_log / (n * dt), max_r

if __name__ == "__main__":
    ok, lam, mr = simulate(0.80, -0.45)
    assert ok and lam > 0.05, f"Default Coullet failed: ok={ok}, lam={lam}"
    print(f"Default Coullet (a=0.80, c=-0.45): bounded={ok}, lambda1={lam:.4f}, max_r={mr:.2f}")
    grid_ok = 0
    for i in range(5):
        for j in range(5):
            a = round(0.76 + 0.02 * i, 2)
            c = round(-0.47 + 0.01 * j, 2)
            b, _, _ = simulate(a, c, steps=3000)
            if b: grid_ok += 1
    assert grid_ok == 25, f"Expected 25/25 bounded, got {grid_ok}/25"
    print(f"Coullet 5x5 grid boundedness: {grid_ok}/25 VERIFIED")
