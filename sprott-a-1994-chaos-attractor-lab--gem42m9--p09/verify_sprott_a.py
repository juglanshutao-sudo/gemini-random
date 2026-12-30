#!/usr/bin/env python3
"""Verify Sprott Case A (1994) boundedness on [0.85, 1.15] and positive Lyapunov exponent."""
import math
import numpy as np

def f(s, a):
    return np.array([s[1], -s[0] + s[1] * s[2], a - s[1] * s[1]])

def rk4(s, a, dt=0.01):
    k1 = f(s, a); k2 = f(s + 0.5*dt*k1, a); k3 = f(s + 0.5*dt*k2, a); k4 = f(s + dt*k3, a)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

a_vals = [round(0.85 + 0.02*i, 2) for i in range(16)]
for a in a_vals:
    s = np.array([0.0, 5.0, 0.0])
    for _ in range(10000):
        s = rk4(s, a, 0.01)
        assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 100, f"Unbounded at a={a}"

s = np.array([0.0, 5.0, 0.0])
for _ in range(3000): s = rk4(s, 1.0, 0.01)
sp = s + np.array([1e-7, 0.0, 0.0])
acc = 0.0; n_r = 0
for i in range(15000):
    s = rk4(s, 1.0, 0.01); sp = rk4(sp, 1.0, 0.01)
    if (i + 1) % 20 == 0:
        d = np.linalg.norm(sp - s)
        acc += math.log(max(d, 1e-30) / 1e-7)
        sp = s + (sp - s) * (1e-7 / max(d, 1e-30))
        n_r += 1
lam1 = acc / (n_r * 20 * 0.01)
assert lam1 > 0.01, f"Expected chaotic lambda1 > 0.01, got {lam1}"
print(f"[PASS] Sprott Case A: {len(a_vals)}/{len(a_vals)} slider values bounded; lambda1(a=1.00) = {lam1:.4f} > 0")
