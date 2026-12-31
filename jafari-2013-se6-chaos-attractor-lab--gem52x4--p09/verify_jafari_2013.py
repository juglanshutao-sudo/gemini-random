#!/usr/bin/env python3
"""RK4 + Benettin Lyapunov verifier for Jafari-Sprott 2013 NE6 no-equilibrium chaotic system."""
import math
import numpy as np

def f(s, a):
    x, y, z = s
    return np.array([y, z, -y - x * z - y * z - a], dtype=float)

def jac(s):
    x, y, z = s
    return np.array([
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [-z, -1.0 - z, -x - y],
    ], dtype=float)

def verify(a=0.75, dt=0.01, steps=40000, trans=10000):
    s = np.array([0.0, 2.0, 0.0], dtype=float)
    v = np.array([1.0, 0.0, 0.0], dtype=float)
    for _ in range(trans):
        k1 = f(s, a); k2 = f(s + 0.5*dt*k1, a); k3 = f(s + 0.5*dt*k2, a); k4 = f(s + dt*k3, a)
        s = s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)
    lyap, max_r, div_sum = 0.0, 0.0, 0.0
    for _ in range(steps):
        k1 = f(s, a); k2 = f(s + 0.5*dt*k1, a); k3 = f(s + 0.5*dt*k2, a); k4 = f(s + dt*k3, a)
        kv1 = jac(s) @ v
        kv2 = jac(s + 0.5*dt*k1) @ (v + 0.5*dt*kv1)
        kv3 = jac(s + 0.5*dt*k2) @ (v + 0.5*dt*kv2)
        kv4 = jac(s + dt*k3) @ (v + dt*kv3)
        s = s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)
        v = v + (dt/6.0)*(kv1 + 2*kv2 + 2*kv3 + kv4)
        r = float(np.linalg.norm(s))
        if r > max_r: max_r = r
        div_sum += -(s[0] + s[1])
        nv = float(np.linalg.norm(v))
        lyap += math.log(nv)
        v /= nv
    return lyap / (steps * dt), max_r, div_sum / steps

if __name__ == "__main__":
    for a in [0.74, 0.75, 0.76]:
        l1, mr, mdiv = verify(a)
        assert l1 > 0.0 and mr < 20.0, f"a={a} failed: l1={l1}, mr={mr}"
        print(f"Jafari-2013-NE6 a={a:.2f}: lambda1={l1:.5f} maxR={mr:.3f} meanDiv={mdiv:.4f} equilibria=0")
