#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Benettin Lyapunov verifier for Qi 3D chaos attractor (Batch 29 P09)."""
import math

def f(x, y, z, a, b, c=28.0):
    return (a*(y - x) + y*z, c*x - y - x*z, x*y - b*z)

def rk4(s, a, b, dt):
    k1 = f(*s, a, b)
    k2 = f(s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2], a, b)
    k3 = f(s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2], a, b)
    k4 = f(s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2], a, b)
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6,
    )

def verify(a, b, dt=0.001, steps=8000, trans=2000):
    s = (1.0, 2.0, 3.0)
    s2 = (1.0 + 1e-7, 2.0, 3.0)
    rmax, lyap = 0.0, 0.0
    for i in range(steps):
        s = rk4(s, a, b, dt)
        s2 = rk4(s2, a, b, dt)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        assert math.isfinite(r) and r < 250.0, f"Unbounded at a={a}, b={b}: R={r}"
        d = math.sqrt(sum((s2[j]-s[j])**2 for j in range(3)))
        if d > 0:
            if i >= trans:
                rmax = max(rmax, r)
                lyap += math.log(d / 1e-7)
            sc = 1e-7 / d
            s2 = tuple(s[j] + (s2[j]-s[j])*sc for j in range(3))
    return rmax, lyap / ((steps - trans) * dt)

checked = 0
for a in (30.0, 32.5, 35.0, 37.5, 40.0):
    for b in (7.0, 7.5, 8.0, 8.5, 9.0):
        rmax, l1 = verify(a, b)
        checked += 1
        if (a, b) in ((35.0, 8.0), (30.0, 7.0), (40.0, 9.0)):
            print(f"Qi a={a:.1f}, b={b:.1f}: R_max={rmax:.3f}, lambda1={l1:.4f}, div={-(a+1+b):.1f}")
print(f"[PASS] Qi 3D attractor bounded across all {checked} 2D slider grid combinations.")
