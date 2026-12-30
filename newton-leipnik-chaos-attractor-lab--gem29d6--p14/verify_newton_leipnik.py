#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Benettin Lyapunov verifier for Newton-Leipnik chaos attractor (Batch 29 P14)."""
import math

def f(x, y, z, a, b):
    return (-a*x + y + 10.0*y*z, -x - 0.4*y + 5.0*x*z, b*z - 5.0*x*y)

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

def verify(a, b, dt=0.01, steps=8000, trans=2000):
    s = (0.349, 0.0, -0.16)
    s2 = (0.349 + 1e-7, 0.0, -0.16)
    rmax, lyap = 0.0, 0.0
    for i in range(steps):
        s = rk4(s, a, b, dt)
        s2 = rk4(s2, a, b, dt)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        assert math.isfinite(r) and r < 5.0, f"Unbounded at a={a}, b={b}: R={r}"
        d = math.sqrt(sum((s2[j]-s[j])**2 for j in range(3)))
        if d > 0:
            if i >= trans:
                rmax = max(rmax, r)
                lyap += math.log(d / 1e-7)
            sc = 1e-7 / d
            s2 = tuple(s[j] + (s2[j]-s[j])*sc for j in range(3))
    return rmax, lyap / ((steps - trans) * dt)

checked = 0
for a in (0.38, 0.39, 0.40, 0.41, 0.42):
    for b in (0.165, 0.170, 0.175, 0.180, 0.185):
        rmax, l1 = verify(a, b)
        checked += 1
        if (a, b) in ((0.40, 0.175), (0.38, 0.165), (0.42, 0.185)):
            print(f"Newton-Leipnik a={a:.2f}, b={b:.3f}: R_max={rmax:.4f}, lambda1={l1:.4f}, div={(-a-0.4+b):.3f}")
print(f"[PASS] Newton-Leipnik bounded across all {checked} 2D slider grid combinations.")
