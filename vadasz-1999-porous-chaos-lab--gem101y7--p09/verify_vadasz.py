#!/usr/bin/env python3
"""Vadasz (1999) Porous Media Thermal Convection Chaos — RK4 & Benettin Lyapunov Verifier (V3)."""
import math

def deriv(x, y, z, alpha=5.0, gamma=0.5, R=25.0):
    return (alpha * (y - x), R * x - y - (R - 1.0) * x * z, 4.0 * gamma * (x * y - z))

def rk4_step(x, y, z, dt, alpha, gamma, R):
    k1 = deriv(x, y, z, alpha, gamma, R)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], alpha, gamma, R)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], alpha, gamma, R)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], alpha, gamma, R)
    return (
        x + dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6.0,
        y + dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6.0,
        z + dt*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2])/6.0,
    )

def lyapunov(R, alpha=5.0, gamma=0.5, dt=0.005, warm=2000, steps=12000):
    x, y, z = 0.9, 0.9, 0.5
    for _ in range(warm):
        x, y, z = rk4_step(x, y, z, dt, alpha, gamma, R)
    eps = 1e-7
    x2, y2, z2 = x + eps, y, z
    acc = 0.0
    max_r = 0.0
    valid_steps = 0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, dt, alpha, gamma, R)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt, alpha, gamma, R)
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
    for R in (22.0, 25.0, 30.0):
        l1, mr = lyapunov(R)
        print(f"R={R:.1f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.5 and mr < 10.0
