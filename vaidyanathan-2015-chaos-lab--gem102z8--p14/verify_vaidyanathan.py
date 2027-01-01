#!/usr/bin/env python3
"""RK4 + Benettin maximum Lyapunov exponent verifier for Vaidyanathan (2015) 3D chaotic system.
dx/dt = a*(y - x), dy/dt = b*x - x*z, dz/dt = x^2 - c*z (classic Vaidyanathan 2015: a=10, b=40, c=2.5)
"""
import math

def rhs(x, y, z, a, b, c):
    return a * (y - x), b * x - x * z, x * x - c * z

def rk4_step(x, y, z, dt, a, b, c):
    k1 = rhs(x, y, z, a, b, c)
    k2 = rhs(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a, b, c)
    k3 = rhs(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a, b, c)
    k4 = rhs(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a, b, c)
    return (
        x + dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6.0,
        y + dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6.0,
        z + dt*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2])/6.0,
    )

def benettin_lyap(a=10.0, b=40.0, c=2.5, dt=0.002, steps=40000, warm=5000):
    x, y, z = 1.0, 1.0, 1.0
    for _ in range(warm):
        x, y, z = rk4_step(x, y, z, dt, a, b, c)
    d0 = 1e-7
    px, py, pz = x + d0, y, z
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y, z = rk4_step(x, y, z, dt, a, b, c)
        px, py, pz = rk4_step(px, py, pz, dt, a, b, c)
        r = math.sqrt(x*x + y*y + z*z)
        if r > max_r: max_r = r
        dx, dy, dz = px - x, py - y, pz - z
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        acc += math.log(max(dist, 1e-15) / d0)
        scale = d0 / max(dist, 1e-15)
        px, py, pz = x + dx*scale, y + dy*scale, z + dz*scale
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for b_val in (36.0, 40.0, 44.0):
        lam, mr = benettin_lyap(10.0, b_val, 2.5)
        print(f"Vaidyanathan (a=10, b={b_val}, c=2.5): lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.1 and mr < 200.0
