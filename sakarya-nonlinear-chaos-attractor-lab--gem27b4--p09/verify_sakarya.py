#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Lyapunov verifier for Sakarya chaos attractor (Batch 27 P09, V3)."""
import math

def f(x, y, z, a, b):
    return (-x + y + y * z, -x - y + a * x * z, z - b * x * y)

def rk4(x, y, z, a, b, dt):
    k1 = f(x, y, z, a, b)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a, b)
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a, b)
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a, b)
    return (
        x + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
        y + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
        z + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6,
    )

def verify(a, b, dt=0.005):
    x, y, z = 1.0, -1.0, 1.0
    x2, y2, z2 = x + 1e-7, y, z
    rmax, lyap_sum = 0.0, 0.0
    for i in range(6500):
        x, y, z = rk4(x, y, z, a, b, dt)
        x2, y2, z2 = rk4(x2, y2, z2, a, b, dt)
        r = math.sqrt(x*x + y*y + z*z)
        assert math.isfinite(r) and r < 80.0, f"Unbounded at a={a}, b={b}: R={r}"
        if i >= 1500:
            rmax = max(rmax, r)
            d = math.sqrt((x2-x)**2 + (y2-y)**2 + (z2-z)**2)
            if d > 0:
                lyap_sum += math.log(d / 1e-7)
                s = 1e-7 / d
                x2, y2, z2 = x + (x2-x)*s, y + (y2-y)*s, z + (z2-z)*s
    return rmax, lyap_sum / (5000 * dt)

checked = 0
for a in (0.30, 0.35, 0.40, 0.45, 0.50):
    for b in (0.25, 0.30, 0.35, 0.40):
        rmax, l1 = verify(a, b)
        checked += 1
        if (a, b) in ((0.40, 0.30), (0.30, 0.25), (0.50, 0.40)):
            print(f"Sakarya a={a:.2f}, b={b:.2f}: div=-1.00, R_max={rmax:.3f}, lambda1={l1:.4f}")
print(f"[PASS] Sakarya bounded across all {checked} 2D slider grid combinations (6500 steps aligned with HTML).")
