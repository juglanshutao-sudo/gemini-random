#!/usr/bin/env python3
"""Full-slider-range RK4 boundedness & Benettin Lyapunov verifier for Lorenz-84 (1984)."""
import math

def rk4(x, y, z, F, G, a=0.25, b=4.0, dt=0.01):
    def f(u, v, w): return (-v*v - w*w - a*u + a*F, u*v - b*u*w - v + G, b*u*v + u*w - w)
    k1 = f(x, y, z)
    k2 = f(x+0.5*dt*k1[0], y+0.5*dt*k1[1], z+0.5*dt*k1[2])
    k3 = f(x+0.5*dt*k2[0], y+0.5*dt*k2[1], z+0.5*dt*k2[2])
    k4 = f(x+dt*k3[0], y+dt*k3[1], z+dt*k3[2])
    return (x+(dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), y+(dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]), z+(dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]))

def verify(F=8.0, G=1.0, dt=0.01):
    st = (1.0, 0.5, 0.5)
    for _ in range(3000): st = rk4(*st, F, G, dt=dt)
    eps = 1e-6; p = (st[0]+eps, st[1], st[2])
    ls = 0.0; rm = 0.0; N = 15000
    for i in range(N):
        st = rk4(*st, F, G, dt=dt); p = rk4(*p, F, G, dt=dt)
        r = math.sqrt(st[0]**2 + st[1]**2 + st[2]**2)
        assert math.isfinite(r) and r < 20.0, f"Unbounded at F={F}, G={G}"
        rm = max(rm, r)
        if (i + 1) % 10 == 0:
            dist = math.sqrt((p[0]-st[0])**2 + (p[1]-st[1])**2 + (p[2]-st[2])**2) or eps
            ls += math.log(dist / eps)
            sc = eps / dist
            p = (st[0]+(p[0]-st[0])*sc, st[1]+(p[1]-st[1])*sc, st[2]+(p[2]-st[2])*sc)
    return rm, ls / (N * dt)

if __name__ == "__main__":
    checked = 0
for k in range(16):
    F = round(6.0 + 0.2 * k, 2)
    for g in (0.5, 1.0, 1.5):
        rmax, lyap = verify(F, g)
        assert math.isfinite(rmax) and rmax < 25.0, f"Unbounded at F={F}, G={g}: {rmax}"
        checked += 1
        if F in (6.0, 8.0, 9.0) and g == 1.0:
            print(f"F={F:.1f}, G=1.0: R_max={rmax:.3f}, lambda1={lyap:.4f}")
print(f"[PASS] Lorenz-84 bounded across 2D slider grid ({checked} points: F in [6.0,9.0] x G in {{0.5,1.0,1.5}}).")
