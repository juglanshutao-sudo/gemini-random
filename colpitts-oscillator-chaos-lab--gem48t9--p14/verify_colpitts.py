#!/usr/bin/env python3
"""Numerical verification for Colpitts (1994) transistor oscillator chaotic attractor:
dx/dt = g*(z - (exp(-y) - 1)), dy/dt = z, dz/dt = -x - y - b*z (b=0.70, g in [5.0, 8.0]).
"""
import math


def colpitts_deriv(s, g, b=0.70):
    x, y, z = s
    return (g * (z - (math.exp(-y) - 1.0)), z, -x - y - b * z)


def rk4_step(s, dt, g):
    k1 = colpitts_deriv(s, g)
    k2 = colpitts_deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), g)
    k3 = colpitts_deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), g)
    k4 = colpitts_deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), g)
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0,
    )


def verify_colpitts():
    dt, eps, transient, measure = 0.005, 1e-7, 3000, 12000
    out = {}
    for g in [5.0, 6.0, 7.0, 8.0]:
        s1, s2 = (0.1, 0.0, 0.1), (0.1 + eps, 0.0, 0.1)
        lsum, nr, maxr = 0.0, 0, 0.0
        for step in range(transient + measure):
            s1 = rk4_step(s1, dt, g)
            s2 = rk4_step(s2, dt, g)
            r = math.sqrt(s1[0]**2 + s1[1]**2 + s1[2]**2)
            assert math.isfinite(r) and r < 50.0, f"Unbounded at g={g}"
            if r > maxr:
                maxr = r
            if (step + 1) % 10 == 0:
                dx, dy, dz = s2[0]-s1[0], s2[1]-s1[1], s2[2]-s1[2]
                d = math.sqrt(dx*dx + dy*dy + dz*dz)
                if step >= transient:
                    lsum += math.log(d / eps)
                    nr += 1
                sc = eps / d
                s2 = (s1[0]+dx*sc, s1[1]+dy*sc, s1[2]+dz*sc)
        out[g] = (round(lsum / (nr * 10 * dt), 4), round(maxr, 2))
    assert out[7.0][0] > 0.03, f"Expected positive Lyapunov at g=7.0, got {out[7.0]}"
    print("PASS: Colpitts (1994) boundedness & Lyapunov exponents verified:", out)


if __name__ == "__main__":
    verify_colpitts()
