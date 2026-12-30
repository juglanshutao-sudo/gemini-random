#!/usr/bin/env python3
"""Verify Sprott I (1994) boundedness and positive largest Lyapunov exponent."""
import math

def f(y, a):
    x, yy, z = y
    return [-a * yy, x + z, x + yy * yy - z]

def rk4(y, dt, a):
    k1 = f(y, a)
    k2 = f([y[i]+0.5*dt*k1[i] for i in range(3)], a)
    k3 = f([y[i]+0.5*dt*k2[i] for i in range(3)], a)
    k4 = f([y[i]+dt*k3[i] for i in range(3)], a)
    return [y[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

def lyapunov(a=0.2, dt=0.02, burn=2000, steps=25000):
    y = [0.1, 0.1, 0.1]
    for _ in range(burn): y = rk4(y, dt, a)
    eps = 1e-7
    y2 = [y[0]+eps, y[1], y[2]]
    s = 0.0
    for _ in range(steps):
        y = rk4(y, dt, a)
        y2 = rk4(y2, dt, a)
        d = math.sqrt(sum((y2[i]-y[i])**2 for i in range(3)))
        s += math.log(d / eps)
        y2 = [y[i] + (y2[i]-y[i]) * (eps / d) for i in range(3)]
    return s / (steps * dt)

if __name__ == "__main__":
    # Verify full slider range [0.16, 0.26] is bounded (21 points)
    for k in range(21):
        a = 0.16 + 0.005 * k
        y = [0.1, 0.1, 0.1]
        max_r = 0.0
        for _ in range(8000):
            y = rk4(y, 0.02, a)
            r = math.sqrt(sum(v*v for v in y))
            assert math.isfinite(r) and r < 1000, f"Unbounded at a={a}"
            if r > max_r: max_r = r
    lam1 = lyapunov(0.2)
    assert lam1 > 0.01, f"Expected positive lambda1 at a=0.2, got {lam1}"
    print(f"[PASS] Sprott I: 21/21 slider values bounded; lambda1(a=0.2) = {lam1:.4f} > 0")
