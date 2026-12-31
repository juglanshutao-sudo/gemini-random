#!/usr/bin/env python3
"""RK4 & Benettin Maximal Lyapunov Exponent verifier for Sprott Case J (1994)."""
import math

def deriv(x, y, z, a=2.0):
    return (a * z, -a * y + z, -x + y + y * y)

def rk4_step(x, y, z, dt, a):
    k1 = deriv(x, y, z, a)
    k2 = deriv(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2], a)
    k3 = deriv(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2], a)
    k4 = deriv(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2], a)
    return (
        x + (dt/6.0)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        y + (dt/6.0)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        z + (dt/6.0)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def lyapunov(a, dt=0.01, warmup=10000, steps=40000, renorm=20):
    x, y, z = 0.1, 0.1, 0.1
    for _ in range(warmup):
        x, y, z = rk4_step(x, y, z, dt, a)
    eps = 1e-7
    px, py, pz = x + eps, y, z
    l_sum = 0.0
    max_r = 0.0
    for s in range(1, steps + 1):
        x, y, z = rk4_step(x, y, z, dt, a)
        px, py, pz = rk4_step(px, py, pz, dt, a)
        max_r = max(max_r, math.sqrt(x*x + y*y + z*z))
        if s % renorm == 0:
            dx, dy, dz = px - x, py - y, pz - z
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            if d > 0:
                l_sum += math.log(d / eps)
            px, py, pz = x + dx * (eps / d), y + dy * (eps / d), z + dz * (eps / d)
    return l_sum / (steps * dt), max_r

if __name__ == "__main__":
    for a in (1.9, 2.0, 2.1):
        lam, mr = lyapunov(a)
        print(f"Sprott-J a={a}: lambda1={lam:+.5f} maxR={mr:.3f}")
        assert mr < 50.0 and (a > 2.0 or lam > 0.05), f"Unexpected at a={a}: lam={lam}, mr={mr}"
    print("SPROTT-J VERIFIER PASS")
