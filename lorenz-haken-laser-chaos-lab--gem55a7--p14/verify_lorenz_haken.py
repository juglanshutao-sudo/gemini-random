#!/usr/bin/env python3
"""Coupled RK4 variational Lyapunov verifier for Lorenz-Haken (1975) single-mode laser chaos."""
import math

def f_lh(x, y, z, sigma=3.0, b=1.0, r=25.0):
    return (-sigma * (x - y), -y + (r - z) * x, -b * z + x * y)

def jac_lh(x, y, z, sigma=3.0, b=1.0, r=25.0):
    return (
        (-sigma, sigma, 0.0),
        (r - z, -1.0, -x),
        (y, x, -b),
    )

def rk4_lyap(sigma=3.0, b=1.0, r=25.0, dt=0.005, warmup=4000, steps=20000):
    x, y, z = 1.0, 1.0, 1.0
    vx, vy, vz = 1.0, 0.0, 0.0

    def step(x, y, z, vx, vy, vz):
        def rhs(sx, sy, sz, dvx, dvy, dvz):
            fx, fy, fz = f_lh(sx, sy, sz, sigma, b, r)
            J = jac_lh(sx, sy, sz, sigma, b, r)
            jvx = J[0][0] * dvx + J[0][1] * dvy + J[0][2] * dvz
            jvy = J[1][0] * dvx + J[1][1] * dvy + J[1][2] * dvz
            jvz = J[2][0] * dvx + J[2][1] * dvy + J[2][2] * dvz
            return fx, fy, fz, jvx, jvy, jvz

        k1 = rhs(x, y, z, vx, vy, vz)
        k2 = rhs(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2],
                 vx + 0.5*dt*k1[3], vy + 0.5*dt*k1[4], vz + 0.5*dt*k1[5])
        k3 = rhs(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2],
                 vx + 0.5*dt*k2[3], vy + 0.5*dt*k2[4], vz + 0.5*dt*k2[5])
        k4 = rhs(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2],
                 vx + dt*k3[3], vy + dt*k3[4], vz + dt*k3[5])
        return (
            x + (dt/6.0)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
            y + (dt/6.0)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
            z + (dt/6.0)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
            vx + (dt/6.0)*(k1[3] + 2*k2[3] + 2*k3[3] + k4[3]),
            vy + (dt/6.0)*(k1[4] + 2*k2[4] + 2*k3[4] + k4[4]),
            vz + (dt/6.0)*(k1[5] + 2*k2[5] + 2*k3[5] + k4[5]),
        )

    for _ in range(warmup):
        x, y, z, vx, vy, vz = step(x, y, z, vx, vy, vz)
        nrm = math.sqrt(vx*vx + vy*vy + vz*vz)
        vx, vy, vz = vx/nrm, vy/nrm, vz/nrm

    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y, z, vx, vy, vz = step(x, y, z, vx, vy, vz)
        nrm = math.sqrt(vx*vx + vy*vy + vz*vz)
        lyap_sum += math.log(nrm)
        vx, vy, vz = vx/nrm, vy/nrm, vz/nrm
        max_r = max(max_r, math.sqrt(x*x + y*y + z*z))
    return lyap_sum / (steps * dt), max_r

if __name__ == "__main__":
    for r_val in (22.0, 25.0, 30.0):
        l1, mr = rk4_lyap(r=r_val)
        print(f"Lorenz-Haken sigma=3 b=1 r={r_val:.1f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        assert l1 > 0.1 and mr < 100.0
    print("P14 VERIFY PASS")
