#!/usr/bin/env python3
"""Benettin RK4 Largest Lyapunov Exponent verifier for Smooth-Air-Gap PMSM Chaos (Li et al. 2002)."""
import math


def f(x, y, z, sigma=5.46, gamma=20.0):
    return (-x + y * z, -y - x * z + gamma * z, sigma * (y - z))


def rk4(s, dt, sigma, gamma):
    x, y, z = s
    k1 = f(x, y, z, sigma, gamma)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], sigma, gamma)
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], sigma, gamma)
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], sigma, gamma)
    return (x + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
            y + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
            z + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)


def verify(gamma, sigma=5.46, dt=0.005, warm=4000, steps=16000):
    s = (0.5, 0.5, 0.5)
    for _ in range(warm):
        s = rk4(s, dt, sigma, gamma)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, sigma, gamma)
        sp = rk4(sp, dt, sigma, gamma)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > maxr: maxr = r
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(d / eps)
        sp = (s[0] + eps*dx/d, s[1] + eps*dy/d, s[2] + eps*dz/d)
    return lsum / (steps * dt), maxr


if __name__ == "__main__":
    for g in (18.0, 20.0, 25.0):
        lam, mr = verify(g)
        print(f"PMSM gamma={g}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.1 and mr < 100.0
