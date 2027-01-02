#!/usr/bin/env python3
"""Dadras-Momeni (2010) Multi-Scroll Chaos System RK4 & Benettin Lyapunov Verifier.
dx/dt = y - a*x + b*y*z
dy/dt = c*y - x*z + z
dz/dt = d*x*y - e*z
Canonical parameters: a=3.0, b=2.7, c=1.7, d=2.0, e=9.0
"""
import math

def f(s, a=3.0, b=2.7, c=1.7, d=2.0, e=9.0):
    x, y, z = s
    return (y - a*x + b*y*z, c*y - x*z + z, d*x*y - e*z)

def rk4(s, dt, params):
    k1 = f(s, *params)
    k2 = f((s[0] + 0.5*dt*k1[0], s[1] + 0.5*dt*k1[1], s[2] + 0.5*dt*k1[2]), *params)
    k3 = f((s[0] + 0.5*dt*k2[0], s[1] + 0.5*dt*k2[1], s[2] + 0.5*dt*k2[2]), *params)
    k4 = f((s[0] + dt*k3[0], s[1] + dt*k3[1], s[2] + dt*k3[2]), *params)
    return (
        s[0] + (dt/6.0)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        s[1] + (dt/6.0)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        s[2] + (dt/6.0)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def benettin_lyap(c_val, dt=0.005, warmup=6000, steps=24000):
    params = (3.0, 2.7, c_val, 2.0, 9.0)
    s = (1.1, 2.1, -2.0)
    for _ in range(warmup):
        s = rk4(s, dt, params)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, params)
        sp = rk4(sp, dt, params)
        maxr = max(maxr, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(dist / eps)
        scale = eps / dist
        sp = (s[0] + dx*scale, s[1] + dy*scale, s[2] + dz*scale)
    return lsum / (steps * dt), maxr

if __name__ == "__main__":
    for c_val in (1.7, 2.0, 2.3):
        lam, mr = benettin_lyap(c_val)
        print(f"Dadras c={c_val:.1f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.05 and mr < 100.0
