#!/usr/bin/env python3
"""RK4 & Benettin Maximal Lyapunov Exponent verifier for Hastings-Powell (1991) 3-species food chain."""
import math

def deriv(x, y, z, b1=3.0, a1=5.0, a2=0.1, b2=2.0, d1=0.4, d2=0.01):
    f1 = (a1 * x) / (1.0 + b1 * x)
    f2 = (a2 * y) / (1.0 + b2 * y)
    return (
        x * (1.0 - x) - f1 * y,
        f1 * y - f2 * z - d1 * y,
        f2 * z - d2 * z,
    )

def rk4_step(x, y, z, dt, b1):
    k1 = deriv(x, y, z, b1)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], b1)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], b1)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], b1)
    return (
        x + (dt/6.0)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        y + (dt/6.0)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        z + (dt/6.0)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def lyapunov(b1, dt=0.05, warmup=20000, steps=40000, renorm=20):
    x, y, z = 0.75, 0.25, 8.5
    for _ in range(warmup):
        x, y, z = rk4_step(x, y, z, dt, b1)
    eps = 1e-7
    px, py, pz = x + eps, y, z
    l_sum = 0.0
    max_r = 0.0
    for s in range(1, steps + 1):
        x, y, z = rk4_step(x, y, z, dt, b1)
        px, py, pz = rk4_step(px, py, pz, dt, b1)
        max_r = max(max_r, math.sqrt(x*x + y*y + z*z))
        if s % renorm == 0:
            dx, dy, dz = px - x, py - y, pz - z
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            if d > 0:
                l_sum += math.log(d / eps)
            px, py, pz = x + dx * (eps / d), y + dy * (eps / d), z + dz * (eps / d)
    return l_sum / (steps * dt), max_r

if __name__ == "__main__":
    for b1 in (2.8, 3.0, 3.2):
        lam, mr = lyapunov(b1)
        print(f"Hastings-Powell b1={b1}: lambda1={lam:+.5f} maxR={mr:.3f}")
        assert lam > 0.0 and mr < 50.0, f"Unexpected non-chaotic or diverging at b1={b1}"
    print("HASTINGS-POWELL VERIFIER PASS")
