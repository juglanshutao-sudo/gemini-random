#!/usr/bin/env python3
"""Munmuangsaen-Srisuchinwong (2011) Piecewise-Linear Chaotic Jerk System — RK4 & Benettin Lyapunov Verifier (V3)."""
import math

def deriv(x, y, z, a=0.6):
    # Minimal chaotic jerk: d3x/dt3 = -a * d2x/dt2 - dx/dt + |x| - 1
    return (y, z, -a * z - y + abs(x) - 1.0)

def rk4_step(x, y, z, dt, a):
    k1 = deriv(x, y, z, a)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a)
    return (
        x + dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6.0,
        y + dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6.0,
        z + dt*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2])/6.0,
    )

def lyapunov(a, dt=0.02, warm=3000, steps=45000):
    x, y, z = 0.1, 0.0, 0.0
    for _ in range(warm):
        x, y, z = rk4_step(x, y, z, dt, a)
    eps = 1e-7
    x2, y2, z2 = x + eps, y, z
    acc = 0.0
    max_r = 0.0
    valid_steps = 0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, dt, a)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt, a)
        r = math.sqrt(x*x + y*y + z*z)
        if not math.isfinite(r):
            raise ValueError("Trajectory diverged to non-finite state")
        max_r = max(max_r, r)
        dx, dy, dz = x2 - x, y2 - y, z2 - z
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        if not math.isfinite(d) or d <= 1e-30:
            x2, y2, z2 = x + eps, y, z
            continue
        acc += math.log(d / eps)
        valid_steps += 1
        s = eps / d
        x2, y2, z2 = x + dx*s, y + dy*s, z + dz*s
    return acc / (max(1, valid_steps) * dt), max_r

if __name__ == "__main__":
    for a in (0.58, 0.60, 0.62):
        l1, mr = lyapunov(a)
        print(f"a={a:.2f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.02 and mr < 20.0
