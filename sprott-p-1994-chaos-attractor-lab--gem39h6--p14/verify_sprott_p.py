#!/usr/bin/env python3
"""Verify Sprott Case P (1994) boundedness on [2.60, 2.80] and positive lambda1(a=2.70)."""
import math, numpy as np

def f(s, a):
    x, y, z = s
    return np.array([a*y + z, -x + y*y, x + y])

def rk4(s, dt, a):
    k1 = f(s, a); k2 = f(s + 0.5*dt*k1, a); k3 = f(s + 0.5*dt*k2, a); k4 = f(s + dt*k3, a)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

if __name__ == "__main__":
    dt = 0.02
    vals = [round(2.60 + i*0.01, 2) for i in range(21)]
    for a in vals:
        s = np.array([0.05, 0.05, 0.05])
        for _ in range(8000):
            s = rk4(s, dt, a)
            assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 1e3, f"Unbounded at a={a}"
    s1 = np.array([0.05, 0.05, 0.05])
    for _ in range(2000): s1 = rk4(s1, dt, 2.70)
    eps = 1e-7; s2 = s1 + np.array([eps, 0.0, 0.0]); lsum = 0.0
    for _ in range(400):
        for _ in range(10): s1 = rk4(s1, dt, 2.70); s2 = rk4(s2, dt, 2.70)
        d = np.linalg.norm(s2 - s1)
        lsum += math.log(d / eps)
        s2 = s1 + (s2 - s1) * (eps / d)
    lam1 = lsum / (400 * 10 * dt)
    assert lam1 > 0.02, f"Expected chaotic lambda1 > 0.02, got {lam1}"
    print(f"[PASS] Sprott P: 21/21 slider values bounded; lambda1(a=2.70) = {lam1:.4f} > 0")
