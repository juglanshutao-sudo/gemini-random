#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Lyapunov verifier for Hadley circulation chaos attractor (Batch 28 P09)."""
import math

def f(x, y, z, a, F):
    return (-y*y - z*z - a*x + a*F, x*y - 4.0*x*z - y + 1.0, 4.0*x*y + x*z - z)

def rk4(s, a, F, dt):
    k1 = f(*s, a, F)
    k2 = f(s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2], a, F)
    k3 = f(s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2], a, F)
    k4 = f(s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2], a, F)
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6,
    )

def verify(a, F, dt=0.01, steps=6000, trans=1500):
    s = (0.1, 0.0, 0.1)
    s2 = (0.1 + 1e-7, 0.0, 0.1)
    rmax, lyap = 0.0, 0.0
    for i in range(steps):
        s = rk4(s, a, F, dt)
        s2 = rk4(s2, a, F, dt)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        assert math.isfinite(r) and r < 25.0, f"Unbounded at a={a}, F={F}: R={r}"
        d = math.sqrt(sum((s2[j]-s[j])**2 for j in range(3)))
        if d > 0:
            if i >= trans:
                rmax = max(rmax, r)
                lyap += math.log(d / 1e-7)
            sc = 1e-7 / d
            s2 = tuple(s[j] + (s2[j]-s[j])*sc for j in range(3))
    return rmax, lyap / ((steps - trans) * dt)

checked = 0
for a in (0.20, 0.22, 0.25, 0.28, 0.30):
    for F in (7.5, 7.8, 8.0, 8.2, 8.5):
        rmax, l1 = verify(a, F)
        checked += 1
        if (a, F) in ((0.25, 8.0), (0.20, 7.5), (0.30, 8.5)):
            print(f"Hadley a={a:.2f}, F={F:.2f}: R_max={rmax:.3f}, lambda1={l1:.4f}")
print(f"[PASS] Hadley bounded across all {checked} 2D slider grid combinations (6000 steps aligned with HTML).")
