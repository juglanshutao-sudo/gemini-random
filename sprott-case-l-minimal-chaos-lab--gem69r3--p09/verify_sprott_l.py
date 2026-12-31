#!/usr/bin/env python3
"""RK4 + Benettin Lyapunov verifier for Sprott Case L (1994): dx=y+a*z, dy=0.9*x^2-y, dz=1-x."""
import math

def f(s, a):
    x, y, z = s
    return (y + a * z, 0.9 * x * x - y, 1.0 - x)

def rk4(s, dt, a):
    k1 = f(s, a)
    k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (
        s[0] + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0,
        s[1] + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0,
        s[2] + dt * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2]) / 6.0,
    )

def analyze(a, dt=0.01, warmup=5000, steps=30000):
    s = (1.0, 0.0, 0.0)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    s2 = (s[0] + 1e-7, s[1], s[2])
    lam = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        s2 = rk4(s2, dt, a)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r:
            max_r = r
        d = math.sqrt((s2[0]-s[0])**2 + (s2[1]-s[1])**2 + (s2[2]-s[2])**2)
        if d > 0:
            lam += math.log(d / 1e-7)
            sc = 1e-7 / d
            s2 = (s[0]+(s2[0]-s[0])*sc, s[1]+(s2[1]-s[1])*sc, s[2]+(s2[2]-s[2])*sc)
    return lam / (steps * dt), max_r

if __name__ == "__main__":
    for a in (3.88, 3.90, 3.92):
        lam, mr = analyze(a)
        print(f"Sprott-L a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.01 and mr < 60.0
