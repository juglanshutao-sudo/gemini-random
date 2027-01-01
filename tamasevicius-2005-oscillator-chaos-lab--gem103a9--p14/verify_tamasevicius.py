#!/usr/bin/env python3
"""Numerical verification for Tamaševičius (2005) Diode Chaotic Oscillator."""
import math

def rk4_step(x, y, z, a, b, c, k, dt):
    def f(x, y, z):
        diode = k * (x - 1.0) if x > 1.0 else 0.0
        return a * x - y - z, x - b * y, c * (diode - z)
    k1 = f(x, y, z)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2])
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2])
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2])
    return (
        x + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0,
        y + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0,
        z + dt * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2]) / 6.0,
    )

def analyze(a, b=0.0, c=1.5, k=15.0, dt=0.005, steps=35000, trans=10000):
    x, y, z = 0.2, 0.1, 0.0
    dx, dy, dz = 1e-6, 0.0, 0.0
    max_r = 0.0
    lyap_sum = 0.0
    lyap_n = 0
    for i in range(steps):
        x2, y2, z2 = rk4_step(x + dx, y + dy, z + dz, a, b, c, k, dt)
        x, y, z = rk4_step(x, y, z, a, b, c, k, dt)
        r = math.sqrt(x*x + y*y + z*z)
        nx, ny, nz = x2 - x, y2 - y, z2 - z
        d = math.sqrt(nx*nx + ny*ny + nz*nz)
        if i >= trans:
            if r > max_r:
                max_r = r
            if d > 0:
                lyap_sum += math.log(d / 1e-6)
                lyap_n += 1
        if d > 0:
            s = 1e-6 / d
            dx, dy, dz = nx * s, ny * s, nz * s
    return max_r, lyap_sum / (lyap_n * dt)

def main():
    presets = [
        ("Canonical Chaotic (a=0.70)", 0.70, 0.0, 1.5, 15.0),
        ("Lower Scroll (a=0.60)", 0.60, 0.0, 1.5, 15.0),
        ("Expanded Fold (a=0.80)", 0.80, 0.0, 1.5, 15.0),
    ]
    for name, a, b, c, k in presets:
        mr, lam = analyze(a, b, c, k)
        print(f"{name}: maxR={mr:.4f}, lambda1={lam:+.5f}")
        assert 2.0 < mr < 25.0, f"Unbounded or collapsed: {mr}"
        assert lam > 0.03, f"Non-chaotic lambda1={lam}"
    print("TAMASEVICIUS_VERIFICATION_PASS")

if __name__ == "__main__":
    main()
