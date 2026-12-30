#!/usr/bin/env python3
"""Full-grid RK4 boundedness & Benettin Lyapunov verifier for Shimizu-Morioka (1980)."""
import math

def rk4(x, y, z, alpha, lam, dt=0.01):
    def f(u, v, w): return (v, u - lam*v - u*w, -alpha*w + u*u)
    k1 = f(x, y, z)
    k2 = f(x+0.5*dt*k1[0], y+0.5*dt*k1[1], z+0.5*dt*k1[2])
    k3 = f(x+0.5*dt*k2[0], y+0.5*dt*k2[1], z+0.5*dt*k2[2])
    k4 = f(x+dt*k3[0], y+dt*k3[1], z+dt*k3[2])
    return (x+(dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), y+(dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]), z+(dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]))

def verify(alpha=0.45, lam=0.75, dt=0.01):
    st = (0.1, 0.0, 0.0)
    for _ in range(3000): st = rk4(*st, alpha, lam, dt)
    eps = 1e-6; p = (st[0]+eps, st[1], st[2])
    ls = 0.0; rm = 0.0; N = 15000
    for i in range(N):
        st = rk4(*st, alpha, lam, dt); p = rk4(*p, alpha, lam, dt)
        r = math.sqrt(st[0]**2 + st[1]**2 + st[2]**2)
        assert math.isfinite(r) and r < 20.0, f"Unbounded at alpha={alpha}, lam={lam}"
        rm = max(rm, r)
        if (i + 1) % 10 == 0:
            dist = math.sqrt((p[0]-st[0])**2 + (p[1]-st[1])**2 + (p[2]-st[2])**2) or eps
            ls += math.log(dist / eps)
            sc = eps / dist
            p = (st[0]+(p[0]-st[0])*sc, st[1]+(p[1]-st[1])*sc, st[2]+(p[2]-st[2])*sc)
    return rm, ls / (N * dt)

if __name__ == "__main__":
    for alpha in (0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
        for lam in (0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
            rm, lam1 = verify(alpha, lam)
            print(f"[PASS] Shimizu-Morioka alpha={alpha:.2f}, lam={lam:.2f}: div={-(alpha+lam):.2f}, R_max={rm:.3f}, lambda1={lam1:.4f}")
