#!/usr/bin/env python3
"""RK4 boundedness & Benettin Lyapunov verifier for Burke-Shaw (1981) attractor."""
import math, sys

def rk4(x, y, z, s, v, dt):
    def f(a, b, c): return (-s*(a + b), -b - s*a*c, s*a*b + v)
    k1 = f(x,y,z)
    k2 = f(x+0.5*dt*k1[0], y+0.5*dt*k1[1], z+0.5*dt*k1[2])
    k3 = f(x+0.5*dt*k2[0], y+0.5*dt*k2[1], z+0.5*dt*k2[2])
    k4 = f(x+dt*k3[0], y+dt*k3[1], z+dt*k3[2])
    return (x+(dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), y+(dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]), z+(dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]))

def verify(s_p=10.0, v_p=4.272, dt=0.005):
    st = (0.1, 0.0, 0.0)
    for _ in range(4000): st = rk4(*st, s_p, v_p, dt)
    eps = 1e-6; p = (st[0]+eps, st[1], st[2])
    ls = 0.0; rm = 0.0; N = 25000
    for i in range(N):
        st = rk4(*st, s_p, v_p, dt); p = rk4(*p, s_p, v_p, dt)
        r = math.sqrt(st[0]**2 + st[1]**2 + st[2]**2)
        assert math.isfinite(r) and r < 20.0
        rm = max(rm, r)
        if (i + 1) % 10 == 0:
            dist = math.sqrt((p[0]-st[0])**2 + (p[1]-st[1])**2 + (p[2]-st[2])**2) or eps
            ls += math.log(dist / eps)
            sc = eps / dist
            p = (st[0]+(p[0]-st[0])*sc, st[1]+(p[1]-st[1])*sc, st[2]+(p[2]-st[2])*sc)
    return rm, ls / (N * dt)

if __name__ == "__main__":
    for s_val in (8.0, 10.0, 12.0):
        for v in (2.0, 4.272, 6.0):
            rmax, lam = verify(s_val, v)
            print(f"[PASS] Burke-Shaw s={s_val:.1f}, v={v}: div={-s_val-1:.2f}, R_max={rmax:.3f}, lambda1={lam:.4f}")
