#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for Liu (2004) chaotic system."""
import math

def deriv(s, a=10.0, b=40.0, c=2.5, k=1.0, h=4.0):
    x, y, z = s
    return (a * (y - x), b * x - k * x * z, -c * z + h * x * x)

def rk4(s, dt, b):
    k1 = deriv(s, b=b)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), b=b)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), b=b)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), b=b)
    return (s[0]+dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
            s[1]+dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
            s[2]+dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0)

def benettin_lyap(b=40.0, dt=0.002, warmup=5000, steps=20000):
    s = (2.2, 2.4, 38.0)
    for _ in range(warmup):
        s = rk4(s, dt, b)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, max_r = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, b)
        sp = rk4(sp, dt, b)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(d / eps)
        sp = (s[0] + dx/d*eps, s[1] + dy/d*eps, s[2] + dz/d*eps)
    return lsum / (steps * dt), max_r

if __name__ == "__main__":
    for b in (36.0, 40.0, 44.0):
        lam, mr = benettin_lyap(b=b)
        assert lam > 0.1 and mr < 120.0, f"Liu failed at b={b}: lam={lam}, mr={mr}"
        print(f"LIU b={b}: lambda1={lam:+.5f}, maxR={mr:.3f}")
