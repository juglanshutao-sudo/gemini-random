#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Lyapunov verifier for Wang-Sun 4-wing attractor (Batch 27 P14, V3)."""
import math

def f(x, y, z, a, d):
    b, c, e, fc = -0.01, 1.0, -1.0, -1.0
    return (a * x + c * y * z, b * x + d * y - x * z, e * z + fc * x * y)

def rk4(x, y, z, a, d, dt):
    k1 = f(x, y, z, a, d)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a, d)
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a, d)
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a, d)
    return (
        x + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
        y + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
        z + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6,
    )

def verify(a, d, dt=0.01):
    x, y, z = 0.2, 0.1, 0.1
    x2, y2, z2 = x + 1e-7, y, z
    rmax, lyap_sum = 0.0, 0.0
    for i in range(9000):
        x, y, z = rk4(x, y, z, a, d, dt)
        x2, y2, z2 = rk4(x2, y2, z2, a, d, dt)
        r = math.sqrt(x*x + y*y + z*z)
        assert math.isfinite(r) and r < 20.0, f"Unbounded at a={a}, d={d}: R={r}"
        if i >= 2000:
            rmax = max(rmax, r)
            dist = math.sqrt((x2-x)**2 + (y2-y)**2 + (z2-z)**2)
            if dist > 0:
                lyap_sum += math.log(dist / 1e-7)
                s = 1e-7 / dist
                x2, y2, z2 = x + (x2-x)*s, y + (y2-y)*s, z + (z2-z)*s
    return rmax, lyap_sum / (7000 * dt)

checked = 0
for a in (0.15, 0.20, 0.25, 0.30):
    for d in (-0.35, -0.40, -0.45, -0.50):
        rmax, l1 = verify(a, d)
        checked += 1
        if (a, d) in ((0.20, -0.40), (0.15, -0.35), (0.30, -0.50)):
            print(f"Wang-Sun a={a:.2f}, d={d:.2f}: div={a+d-1.0:.2f}, R_max={rmax:.3f}, lambda1={l1:.4f}")
print(f"[PASS] Wang-Sun 4-wing attractor bounded across all {checked} 2D slider grid combinations (9000 steps aligned with HTML).")
