#!/usr/bin/env python3
"""2D slider-grid RK4 boundedness & Lyapunov verifier for Bouali chaos attractor (Batch 28 P14)."""
import math

def f(x, y, z, alpha, sp):
    return (x*(4.0 - y) + alpha*z, -y*(1.0 - x*x), -x*(1.5 - sp*z) - 0.05*z)

def rk4(st, alpha, sp, dt):
    k1 = f(*st, alpha, sp)
    k2 = f(st[0]+0.5*dt*k1[0], st[1]+0.5*dt*k1[1], st[2]+0.5*dt*k1[2], alpha, sp)
    k3 = f(st[0]+0.5*dt*k2[0], st[1]+0.5*dt*k2[1], st[2]+0.5*dt*k2[2], alpha, sp)
    k4 = f(st[0]+dt*k3[0], st[1]+dt*k3[1], st[2]+dt*k3[2], alpha, sp)
    return (
        st[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
        st[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
        st[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6,
    )

def verify(alpha, sp, dt=0.005, steps=6000, trans=1500):
    st = (1.0, 0.1, 0.1)
    st2 = (1.0 + 1e-7, 0.1, 0.1)
    rmax, lyap = 0.0, 0.0
    for i in range(steps):
        st = rk4(st, alpha, sp, dt)
        st2 = rk4(st2, alpha, sp, dt)
        r = math.sqrt(st[0]**2 + st[1]**2 + st[2]**2)
        assert math.isfinite(r) and r < 40.0, f"Unbounded at alpha={alpha}, s={sp}: R={r}"
        d = math.sqrt(sum((st2[j]-st[j])**2 for j in range(3)))
        if d > 0:
            if i >= trans:
                rmax = max(rmax, r)
                lyap += math.log(d / 1e-7)
            sc = 1e-7 / d
            st2 = tuple(st[j] + (st2[j]-st[j])*sc for j in range(3))
    return rmax, lyap / ((steps - trans) * dt)

checked = 0
for alpha in (0.25, 0.28, 0.30, 0.32, 0.35):
    for sp in (0.90, 0.95, 1.00, 1.05, 1.10):
        rmax, l1 = verify(alpha, sp)
        checked += 1
        if (alpha, sp) in ((0.30, 1.00), (0.25, 0.90), (0.35, 1.10)):
            print(f"Bouali alpha={alpha:.2f}, s={sp:.2f}: R_max={rmax:.3f}, lambda1={l1:.4f}")
print(f"[PASS] Bouali bounded across all {checked} 2D slider grid combinations (6000 steps aligned with HTML).")
