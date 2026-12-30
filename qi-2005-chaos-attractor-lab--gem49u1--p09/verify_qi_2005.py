#!/usr/bin/env python3
"""Verify boundedness and positive largest Lyapunov exponent for Qi (2005) chaotic system."""
import math

def rk4(s, dt, a, b, c):
    def f(u):
        x, y, z = u
        return [a*(y - x) + y*z, c*x - y - x*z, x*y - b*z]
    k1 = f(s)
    k2 = f([s[i] + 0.5*dt*k1[i] for i in range(3)])
    k3 = f([s[i] + 0.5*dt*k2[i] for i in range(3)])
    k4 = f([s[i] + dt*k3[i] for i in range(3)])
    return [s[i] + (dt/6.0)*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(3)]

a, b, dt = 35.0, 8.0/3.0, 0.002
for c in (75.0, 80.0, 85.0):
    s = [1.0, 2.0, 3.0]
    for _ in range(2000): s = rk4(s, dt, a, b, c)
    eps = 1e-7
    sp = [s[0]+eps, s[1], s[2]]
    acc, max_r = 0.0, 0.0
    for _ in range(8000):
        s = rk4(s, dt, a, b, c)
        sp = rk4(sp, dt, a, b, c)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        max_r = max(max_r, r)
        d = math.sqrt(sum((sp[i]-s[i])**2 for i in range(3)))
        acc += math.log(d/eps)
        sp = [s[i] + (sp[i]-s[i])*(eps/d) for i in range(3)]
    lam1 = acc / (8000 * dt)
    assert lam1 > 1.0 and max_r < 250.0, f"Unexpected Qi(2005) dynamics at c={c}: lam1={lam1}, max_r={max_r}"
    print(f"PASS Qi(2005) c={c}: lam1={lam1:.4f}, maxR={max_r:.2f}, div={-(a+1+b):.4f}")
