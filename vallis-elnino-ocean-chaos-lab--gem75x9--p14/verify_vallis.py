#!/usr/bin/env python3
"""Benettin RK4 Largest Lyapunov Exponent verifier for Vallis (1986) El Niño Ocean-Atmosphere Chaos."""
import math


def f(x, y, z, B=102.0, C=3.0, p=0.0):
    return (B * y - C * (x + p), x * z - y, 1.0 - x * y - z)


def rk4(s, dt, B, C, p):
    x, y, z = s
    k1 = f(x, y, z, B, C, p)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], B, C, p)
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], B, C, p)
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], B, C, p)
    return (x + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
            y + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
            z + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)


def verify(B, C=3.0, p=0.0, dt=0.005, warm=4000, steps=16000):
    s = (0.5, 0.2, 0.5)
    for _ in range(warm):
        s = rk4(s, dt, B, C, p)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, B, C, p)
        sp = rk4(sp, dt, B, C, p)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > maxr: maxr = r
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(d / eps)
        sp = (s[0] + eps*dx/d, s[1] + eps*dy/d, s[2] + eps*dz/d)
    return lsum / (steps * dt), maxr


if __name__ == "__main__":
    for B in (90.0, 102.0, 120.0):
        lam, mr = verify(B)
        print(f"Vallis B={B}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.1 and mr < 100.0
