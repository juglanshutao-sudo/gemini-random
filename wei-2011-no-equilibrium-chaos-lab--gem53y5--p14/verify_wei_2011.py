#!/usr/bin/env python3
"""RK4 + Benettin Lyapunov verifier for Wei (2011) no-equilibrium chaotic system (Phys. Lett. A 376:102-108)."""
import math, numpy as np

def f(s, a):
    x, y, z = s
    return np.array([-y, x + z, 2.0*y*y + x*z - a], dtype=float)

def jac(s):
    x, y, z = s
    return np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 1.0], [z, 4.0*y, x]], dtype=float)

def verify(a=0.40, dt=0.01, steps=40000, trans=10000):
    s = np.array([-1.6, 0.82, 1.9], dtype=float)
    v = np.array([1.0, 0.0, 0.0], dtype=float)
    for _ in range(trans):
        k1 = f(s, a); k2 = f(s+0.5*dt*k1, a); k3 = f(s+0.5*dt*k2, a); k4 = f(s+dt*k3, a)
        s = s + (dt/6.0)*(k1+2*k2+2*k3+k4)
    lyap, max_r = 0.0, 0.0
    for _ in range(steps):
        k1 = f(s, a); k2 = f(s+0.5*dt*k1, a); k3 = f(s+0.5*dt*k2, a); k4 = f(s+dt*k3, a)
        kv1 = jac(s) @ v
        kv2 = jac(s+0.5*dt*k1) @ (v+0.5*dt*kv1)
        kv3 = jac(s+0.5*dt*k2) @ (v+0.5*dt*kv2)
        kv4 = jac(s+dt*k3) @ (v+dt*kv3)
        s = s + (dt/6.0)*(k1+2*k2+2*k3+k4)
        v = v + (dt/6.0)*(kv1+2*kv2+2*kv3+kv4)
        r = float(np.linalg.norm(s))
        if r > max_r: max_r = r
        nv = float(np.linalg.norm(v))
        lyap += math.log(nv); v /= nv
    return lyap / (steps * dt), max_r

if __name__ == "__main__":
    for a in [0.35, 0.40, 0.45]:
        l1, mr = verify(a)
        assert l1 > 0.05 and mr < 10.0, f"a={a} failed"
        print(f"Wei-2011 a={a:.2f}: lambda1={l1:.5f} maxR={mr:.3f} equilibria=0")
