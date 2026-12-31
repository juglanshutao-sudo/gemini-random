#!/usr/bin/env python3
"""Verify Ueda (1979) Japanese Attractor: dx=y, dy=-k*y - x^3 + B*cos(t)."""
import math

def rk4_step(x, y, t, dt, k, B):
    def f(x_, y_, t_):
        return y_, -k * y_ - x_**3 + B * math.cos(t_)
    k1x, k1y = f(x, y, t)
    k2x, k2y = f(x + 0.5*dt*k1x, y + 0.5*dt*k1y, t + 0.5*dt)
    k3x, k3y = f(x + 0.5*dt*k2x, y + 0.5*dt*k2y, t + 0.5*dt)
    k4x, k4y = f(x + dt*k3x, y + dt*k3y, t + dt)
    return x + (dt/6)*(k1x + 2*k2x + 2*k3x + k4x), y + (dt/6)*(k1y + 2*k2y + 2*k3y + k4y)

def benettin_lyapunov(k=0.05, B=7.5, dt=0.01, warmup=4000, steps=18000):
    x, y, t = 1.0, 0.0, 0.0
    for _ in range(warmup):
        x, y = rk4_step(x, y, t, dt, k, B)
        t += dt
    eps = 1e-7
    x2, y2 = x + eps, y
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y = rk4_step(x, y, t, dt, k, B)
        x2, y2 = rk4_step(x2, y2, t, dt, k, B)
        t += dt
        max_r = max(max_r, math.hypot(x, y))
        dx, dy = x2 - x, y2 - y
        d = math.hypot(dx, dy)
        if d > 0:
            lyap_sum += math.log(d / eps)
            x2, y2 = x + dx * (eps / d), y + dy * (eps / d)
    return lyap_sum / (steps * dt), max_r

if __name__ == "__main__":
    for k, B in [(0.05, 7.5), (0.05, 7.0), (0.05, 8.0)]:
        l1, mr = benettin_lyapunov(k, B)
        print(f"Ueda k={k}, B={B}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.03 and mr < 20.0
