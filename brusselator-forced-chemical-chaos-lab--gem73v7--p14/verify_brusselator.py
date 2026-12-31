#!/usr/bin/env python3
"""RK4 + Benettin maximal Lyapunov verifier for Forced Brusselator chemical oscillator (Tomita & Kai 1978)."""
import math

def bruss_rhs(x, y, t, a, b, A, omega):
    return a - (b + 1.0) * x + x * x * y + A * math.cos(omega * t), b * x - x * x * y

def rk4_step(x, y, t, dt, a, b, A, omega):
    k1x, k1y = bruss_rhs(x, y, t, a, b, A, omega)
    k2x, k2y = bruss_rhs(x + 0.5*dt*k1x, y + 0.5*dt*k1y, t + 0.5*dt, a, b, A, omega)
    k3x, k3y = bruss_rhs(x + 0.5*dt*k2x, y + 0.5*dt*k2y, t + 0.5*dt, a, b, A, omega)
    k4x, k4y = bruss_rhs(x + dt*k3x, y + dt*k3y, t + dt, a, b, A, omega)
    return (
        x + (dt / 6.0) * (k1x + 2*k2x + 2*k3x + k4x),
        y + (dt / 6.0) * (k1y + 2*k2y + 2*k3y + k4y),
    )

def lyapunov_bruss(a=0.4, b=1.2, A=0.05, omega=0.81, dt=0.01, warmup=4000, steps=18000):
    x, y, t = 0.5, 2.0, 0.0
    for _ in range(warmup):
        x, y = rk4_step(x, y, t, dt, a, b, A, omega)
        t += dt
    d0 = 1e-7
    x2, y2 = x + d0, y
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y = rk4_step(x, y, t, dt, a, b, A, omega)
        x2, y2 = rk4_step(x2, y2, t, dt, a, b, A, omega)
        t += dt
        max_r = max(max_r, math.hypot(x, y))
        dist = math.hypot(x2 - x, y2 - y)
        if dist > 0:
            acc += math.log(dist / d0)
            s = d0 / dist
            x2, y2 = x + (x2 - x) * s, y + (y2 - y) * s
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    # Tomita & Kai (1978) forced Brusselator chaotic window (a=0.4, b=1.2, A=0.05, omega~0.81)
    for w in (0.79, 0.81, 0.83):
        lam, mr = lyapunov_bruss(omega=w)
        print(f"Forced Brusselator omega={w}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert math.isfinite(lam) and mr < 50.0
