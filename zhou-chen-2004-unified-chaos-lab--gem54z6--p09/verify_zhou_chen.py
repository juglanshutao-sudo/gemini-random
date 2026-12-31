#!/usr/bin/env python3
"""Coupled RK4 variational Lyapunov verifier for Zhou-Chen (2004) 3D chaotic system."""
import math


def f_zc(s, a=10.0, b=8.0 / 3.0, c=16.0):
    x, y, z = s
    return [a * (y - x), c * x - x * z, x * y - b * z]


def jac_zc(s, a=10.0, b=8.0 / 3.0, c=16.0):
    x, y, z = s
    return [[-a, a, 0.0], [c - z, 0.0, -x], [y, x, -b]]


def lyapunov_max(c=16.0, dt=0.005, steps=10000, burn=2500):
    x = [1.0, 1.0, 1.0]
    v = [1.0, 0.0, 0.0]

    def step(s, u):
        def mv(J, vec):
            return [sum(J[i][j] * vec[j] for j in range(3)) for i in range(3)]
        def add(p, q, h):
            return [pi + qi * h for pi, qi in zip(p, q)]
        k1 = f_zc(s, c=c); j1 = mv(jac_zc(s, c=c), u)
        s2 = add(s, k1, dt / 2); u2 = add(u, j1, dt / 2)
        k2 = f_zc(s2, c=c); j2 = mv(jac_zc(s2, c=c), u2)
        s3 = add(s, k2, dt / 2); u3 = add(u, j2, dt / 2)
        k3 = f_zc(s3, c=c); j3 = mv(jac_zc(s3, c=c), u3)
        s4 = add(s, k3, dt); u4 = add(u, j3, dt)
        k4 = f_zc(s4, c=c); j4 = mv(jac_zc(s4, c=c), u4)
        ns = [s[i] + dt * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) / 6 for i in range(3)]
        nu = [u[i] + dt * (j1[i] + 2 * j2[i] + 2 * j3[i] + j4[i]) / 6 for i in range(3)]
        return ns, nu

    for _ in range(burn):
        x, v = step(x, v)
        nrm = math.sqrt(sum(vi * vi for vi in v))
        v = [vi / nrm for vi in v]

    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        x, v = step(x, v)
        nrm = math.sqrt(sum(vi * vi for vi in v))
        lsum += math.log(nrm)
        v = [vi / nrm for vi in v]
        r = math.sqrt(sum(xi * xi for xi in x))
        if r > maxr:
            maxr = r
    return lsum / (steps * dt), maxr


if __name__ == "__main__":
    for c_val in (16.0, 18.0, 20.0):
        l1, mr = lyapunov_max(c=c_val)
        assert l1 > 0.02 and mr < 100.0, f"Unexpected regime c={c_val}: l1={l1}, mr={mr}"
        print(f"Zhou-Chen (2004) c={c_val}: lambda1={l1:.5f} maxR={mr:.2f}")
