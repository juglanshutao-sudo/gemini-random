#!/usr/bin/env python3
"""Verify Sprott L (1994) boundedness over [3.85, 4.05] and positive largest Lyapunov exponent."""
import math

def f(y, a):
    x, yy, z = y
    return [yy + a * z, 0.9 * x * x - yy, 1.0 - x]

def rk4(y, dt, a):
    k1 = f(y, a)
    k2 = f([y[i]+0.5*dt*k1[i] for i in range(3)], a)
    k3 = f([y[i]+0.5*dt*k2[i] for i in range(3)], a)
    k4 = f([y[i]+dt*k3[i] for i in range(3)], a)
    return [y[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

def lyapunov(a=3.90, dt=0.02, burn=2000, steps=25000):
    y = [0.1, 0.1, 0.1]
    for _ in range(burn): y = rk4(y, dt, a)
    eps = 1e-7
    y2 = [y[0]+eps, y[1], y[2]]
    s = 0.0
    for _ in range(steps):
        y = rk4(y, dt, a); y2 = rk4(y2, dt, a)
        d = math.sqrt(sum((y2[i]-y[i])**2 for i in range(3)))
        s += math.log(d / eps)
        y2 = [y[i] + (y2[i]-y[i])*(eps/d) for i in range(3)]
    return s / (steps * dt)

if __name__ == "__main__":
    for k in range(21):
        a = 3.85 + 0.01 * k
        y = [0.1, 0.1, 0.1]
        for _ in range(8000):
            y = rk4(y, 0.02, a)
            r = math.sqrt(sum(v*v for v in y))
            assert math.isfinite(r) and r < 1000, f"Unbounded at a={a}"
    lam1 = lyapunov(3.90)
    assert lam1 > 0.01, f"Expected positive lambda1 at a=3.90, got {lam1}"
    print(f"[PASS] Sprott L: 21/21 slider values bounded; lambda1(a=3.90) = {lam1:.4f} > 0")
