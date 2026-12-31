#!/usr/bin/env python3
"""Sprott Case D (1994) minimal chaotic flow: dx=-y, dy=x+z, dz=xz+a*y^2."""
import math

def deriv(s, a):
    x, y, z = s
    return (-y, x + z, x * z + a * y * y)

def rk4(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (
        s[0] + (dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
        s[1] + (dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
        s[2] + (dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]),
    )

def benettin_lyap(a, dt=0.02, warmup=2500, steps=12000):
    s = (-0.1, 0.2, 0.1)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        acc += math.log(dist / eps)
        sp = (s[0] + eps*dx/dist, s[1] + eps*dy/dist, s[2] + eps*dz/dist)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for a in [2.8, 3.0, 3.2]:
        l1, mr = benettin_lyap(a)
        assert l1 > 0.03 and mr < 25.0, f"Unexpected a={a}: l1={l1}, mr={mr}"
        print(f"Sprott-D a={a}: lambda1={l1:+.5f}, maxR={mr:.3f}")
