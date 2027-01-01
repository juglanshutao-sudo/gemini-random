#!/usr/bin/env python3
"""Verify Cai-Tan (2007) chaotic system: dx=a(y-x), dy=b*x + c*y - x*z, dz=x^2 - h*z."""
import math

def f(s, c, a=20.0, b=14.0, h=2.8):
    x, y, z = s
    return (a * (y - x), b * x + c * y - x * z, x * x - h * z)

def rk4(s, dt, c):
    k1 = f(s, c)
    k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), c)
    k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), c)
    k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), c)
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0,
    )

def benettin_lyap(c, dt=0.004, warmup=5000, steps=20000):
    s = (1.0, 1.0, 1.0)
    for _ in range(warmup):
        s = rk4(s, dt, c)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, c)
        sp = rk4(sp, dt, c)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        acc += math.log(d / eps)
        sp = (s[0] + dx*(eps/d), s[1] + dy*(eps/d), s[2] + dz*(eps/d))
    return acc / (steps * dt), max_r

def main():
    for c in (9.8, 10.6, 11.4):
        lam, mr = benettin_lyap(c)
        print(f"c={c:.1f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.1 and mr < 200.0, f"Unexpected chaos metric for c={c}"
    print("CAI-TAN VERIFIER PASS")

if __name__ == "__main__":
    main()
