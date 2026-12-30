#!/usr/bin/env python3
"""RK4 boundedness & Benettin Lyapunov verifier for Arneodo (1981) attractor."""
import math, sys

def rk4(x, y, z, a, dt, b=3.5, c=1.0, d=-1.0):
    def f(u, v, w): return (v, w, -a*u - b*v - c*w + d*u*u*u)
    k1 = f(x,y,z)
    k2 = f(x+0.5*dt*k1[0], y+0.5*dt*k1[1], z+0.5*dt*k1[2])
    k3 = f(x+0.5*dt*k2[0], y+0.5*dt*k2[1], z+0.5*dt*k2[2])
    k4 = f(x+dt*k3[0], y+dt*k3[1], z+dt*k3[2])
    return (x+(dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), y+(dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]), z+(dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]))

def verify(a, dt=0.01):
    s = (0.1, 0.0, 0.0)
    for _ in range(4000): s = rk4(*s, a, dt)
    eps = 1e-6; p = (s[0]+eps, s[1], s[2])
    ls = 0.0; rm = 0.0; N = 25000
    for i in range(N):
        s = rk4(*s, a, dt); p = rk4(*p, a, dt)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        assert math.isfinite(r) and r < 30.0
        rm = max(rm, r)
        if (i + 1) % 10 == 0:
            dist = math.sqrt((p[0]-s[0])**2 + (p[1]-s[1])**2 + (p[2]-s[2])**2) or eps
            ls += math.log(dist / eps)
            sc = eps / dist
            p = (s[0]+(p[0]-s[0])*sc, s[1]+(p[1]-s[1])*sc, s[2]+(p[2]-s[2])*sc)
    return rm, ls / (N * dt)

if __name__ == "__main__":
    for a in [round(-5.7 + 0.1 * i, 1) for i in range(13)]:
        rm, l1 = verify(a)
        print(f"[PASS] Arneodo a={a:.1f}: div=-1.00, R_max={rm:.2f}, lambda1={l1:.4f}")
    _, lc = verify(-5.5)
    assert lc > 0.15, f"Expected chaotic lambda1 at a=-5.5, got {lc}"
    sys.exit(0)
