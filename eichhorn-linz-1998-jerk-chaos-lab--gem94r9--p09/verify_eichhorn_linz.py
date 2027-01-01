#!/usr/bin/env python3
"""Verify Eichhorn-Linz-Hänggi (1998) minimal jerk chaos: dx=y, dy=z, dz=-a*z - y + |x| - 1."""
import math

def f(s, a):
    x, y, z = s
    return (y, z, -a * z - y + abs(x) - 1.0)

def rk4(s, dt, a):
    k1 = f(s, a)
    k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0,
    )

def benettin_lyap(a, dt=0.02, warmup=4000, steps=20000):
    s = (0.1, 0.1, 0.1)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        acc += math.log(d / eps)
        sp = (s[0] + dx*(eps/d), s[1] + dy*(eps/d), s[2] + dz*(eps/d))
    return acc / (steps * dt), max_r

def main():
    for a in (0.55, 0.60, 0.58):
        lam, mr = benettin_lyap(a)
        print(f"a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.01 and mr < 20.0, f"Unexpected chaos metric for a={a}"
    print("EICHHORN-LINZ VERIFIER PASS")

if __name__ == "__main__":
    main()
