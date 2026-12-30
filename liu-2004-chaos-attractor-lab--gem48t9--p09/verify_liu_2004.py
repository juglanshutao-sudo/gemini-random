#!/usr/bin/env python3
"""Numerical verification for Liu (2004) 3D chaotic attractor:
dx/dt = a*(y - x), dy/dt = b*x - k*x*z, dz/dt = -c*z + h*x^2.
Canonical: a=10, b=40, c=2.5, k=1, h=4.
"""
import math


def liu_deriv(s, b):
    x, y, z = s
    return (10.0 * (y - x), b * x - x * z, -2.5 * z + 4.0 * x * x)


def rk4_step(s, dt, b):
    k1 = liu_deriv(s, b)
    k2 = liu_deriv((s[0] + 0.5*dt*k1[0], s[1] + 0.5*dt*k1[1], s[2] + 0.5*dt*k1[2]), b)
    k3 = liu_deriv((s[0] + 0.5*dt*k2[0], s[1] + 0.5*dt*k2[1], s[2] + 0.5*dt*k2[2]), b)
    k4 = liu_deriv((s[0] + dt*k3[0], s[1] + dt*k3[1], s[2] + dt*k3[2]), b)
    return (
        s[0] + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6.0,
        s[1] + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6.0,
        s[2] + dt * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2]) / 6.0,
    )


def verify_liu():
    dt, eps, transient, measure = 0.002, 1e-7, 3000, 12000
    out = {}
    for b in [36.0, 40.0, 44.0]:
        s1, s2 = (2.2, 2.4, 28.0), (2.2 + eps, 2.4, 28.0)
        lsum, nr, maxr = 0.0, 0, 0.0
        for step in range(transient + measure):
            s1 = rk4_step(s1, dt, b)
            s2 = rk4_step(s2, dt, b)
            r = math.sqrt(s1[0]**2 + s1[1]**2 + s1[2]**2)
            assert math.isfinite(r) and r < 200.0, f"Unbounded at b={b}"
            if r > maxr:
                maxr = r
            if (step + 1) % 10 == 0:
                dx, dy, dz = s2[0]-s1[0], s2[1]-s1[1], s2[2]-s1[2]
                d = math.sqrt(dx*dx + dy*dy + dz*dz)
                if step >= transient:
                    lsum += math.log(d / eps)
                    nr += 1
                sc = eps / d
                s2 = (s1[0] + dx*sc, s1[1] + dy*sc, s1[2] + dz*sc)
        out[b] = (round(lsum / (nr * 10 * dt), 4), round(maxr, 2))
    assert out[40.0][0] > 1.0, f"Expected chaotic b=40, got {out[40.0]}"
    print("PASS: Liu (2004) boundedness & Lyapunov exponents verified:", out)


if __name__ == "__main__":
    verify_liu()
