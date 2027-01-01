#!/usr/bin/env python3
"""Kingni et al. (2014) No-Equilibrium 3D Chaotic System RK4 + Benettin Lyapunov Verifier."""
import math

def f(s, a):
    x, y, z = s
    return (y, -x - y * z, abs(x) + x * y - a)

def rk4_step(s, h, a):
    k1 = f(s, a)
    k2 = f((s[0]+0.5*h*k1[0], s[1]+0.5*h*k1[1], s[2]+0.5*h*k1[2]), a)
    k3 = f((s[0]+0.5*h*k2[0], s[1]+0.5*h*k2[1], s[2]+0.5*h*k2[2]), a)
    k4 = f((s[0]+h*k3[0], s[1]+h*k3[1], s[2]+h*k3[2]), a)
    return (s[0]+h*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
            s[1]+h*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
            s[2]+h*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)

def lyapunov(a, h=0.01, warmup=4000, steps=20000):
    s = (0.1, 0.1, 0.1)
    for _ in range(warmup):
        s = rk4_step(s, h, a)
    eps = 1e-7
    sp = (s[0]+eps, s[1], s[2])
    acc = 0.0; max_r = 0.0
    for _ in range(steps):
        s = rk4_step(s, h, a); sp = rk4_step(sp, h, a)
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        if d > 0:
            acc += math.log(d / eps)
            sp = (s[0]+dx*eps/d, s[1]+dy*eps/d, s[2]+dz*eps/d)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
    return acc / (steps * h), max_r

if __name__ == "__main__":
    for a in (1.15, 1.25, 1.35):
        l1, mr = lyapunov(a)
        assert l1 > 0.02, f"Expected chaotic lambda1 > 0.02 for a={a}, got {l1}"
        print(f"Kingni a={a}: lambda1={l1:+.5f}, maxR={mr:.3f}")
