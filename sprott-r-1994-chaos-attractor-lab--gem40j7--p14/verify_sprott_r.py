#!/usr/bin/env python3
"""Verify Sprott Case R (1994) boundedness on [0.75, 0.91] and positive lambda1(a=0.90)."""
import math, numpy as np

def f(s, a):
    x, y, z = s
    return np.array([a - y, 0.4 + z, x*y - z])

def rk4(s, dt, a):
    k1 = f(s, a); k2 = f(s + 0.5*dt*k1, a); k3 = f(s + 0.5*dt*k2, a); k4 = f(s + dt*k3, a)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

if __name__ == "__main__":
    dt = 0.02
    vals = [round(0.75 + i*0.01, 2) for i in range(17)]
    for a in vals:
        s = np.array([0.1, 0.1, 0.1])
        for _ in range(8000):
            s = rk4(s, dt, a)
            assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 1e3, f"Unbounded at a={a}"
    s1 = np.array([0.1, 0.1, 0.1])
    for _ in range(2500): s1 = rk4(s1, dt, 0.90)
    eps = 1e-7; s2 = s1 + np.array([eps, 0.0, 0.0]); lsum = 0.0
    for _ in range(500):
        for _ in range(10): s1 = rk4(s1, dt, 0.90); s2 = rk4(s2, dt, 0.90)
        d = np.linalg.norm(s2 - s1)
        lsum += math.log(d / eps)
        s2 = s1 + (s2 - s1) * (eps / d)
    lam1 = lsum / (500 * 10 * dt)
    assert lam1 > 0.03, f"Expected chaotic lambda1 > 0.03, got {lam1}"
    print(f"[PASS] Sprott R: 17/17 slider values bounded; lambda1(a=0.90) = {lam1:.4f} > 0")
