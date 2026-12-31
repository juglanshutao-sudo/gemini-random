#!/usr/bin/env python3
"""RK4 + Benettin Lyapunov verifier for Li (2008) 3D chaotic system (Phys. Lett. A 372:387-393)."""
import math, numpy as np

A, C, D, E, K = 40.0, 1.833, 0.16, 0.65, 55.0

def f(s, fp):
    x, y, z = s
    return np.array([A*(y - x) + D*x*z, K*x + fp*y - x*z, C*z + x*y - E*x*x], dtype=float)

def jac(s, fp):
    x, y, z = s
    return np.array([
        [-A + D*z, A, D*x],
        [K - z, fp, -x],
        [y - 2*E*x, x, C],
    ], dtype=float)

def verify(fp=20.0, dt=0.002, steps=35000, trans=8000):
    s = np.array([0.1, 0.2, 0.3], dtype=float)
    v = np.array([1.0, 0.0, 0.0], dtype=float)
    for _ in range(trans):
        k1 = f(s, fp); k2 = f(s+0.5*dt*k1, fp); k3 = f(s+0.5*dt*k2, fp); k4 = f(s+dt*k3, fp)
        s = s + (dt/6.0)*(k1+2*k2+2*k3+k4)
    lyap, max_r = 0.0, 0.0
    for _ in range(steps):
        k1 = f(s, fp); k2 = f(s+0.5*dt*k1, fp); k3 = f(s+0.5*dt*k2, fp); k4 = f(s+dt*k3, fp)
        kv1 = jac(s, fp) @ v
        kv2 = jac(s+0.5*dt*k1, fp) @ (v+0.5*dt*kv1)
        kv3 = jac(s+0.5*dt*k2, fp) @ (v+0.5*dt*kv2)
        kv4 = jac(s+dt*k3, fp) @ (v+dt*kv3)
        s = s + (dt/6.0)*(k1+2*k2+2*k3+k4)
        v = v + (dt/6.0)*(kv1+2*kv2+2*kv3+kv4)
        r = float(np.linalg.norm(s))
        if r > max_r: max_r = r
        nv = float(np.linalg.norm(v))
        lyap += math.log(nv); v /= nv
    return lyap / (steps * dt), max_r

if __name__ == "__main__":
    for fp in [16.0, 20.0, 24.0]:
        l1, mr = verify(fp)
        assert l1 > 0.0 and mr < 600.0, f"f={fp} failed"
        print(f"Li-2008 f={fp:.1f}: lambda1={l1:.5f} maxR={mr:.2f}")
