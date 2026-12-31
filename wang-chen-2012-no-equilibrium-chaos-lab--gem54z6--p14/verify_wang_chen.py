#!/usr/bin/env python3
"""Coupled RK4 variational Lyapunov verifier for Wang & Chen (2012) no-equilibrium chaotic system."""
import math


def f_wc(s, a=-0.01):
    x, y, z = s
    return [y, z, -y + 3.0 * y * y - x * x - x * z + a]


def jac_wc(s):
    x, y, z = s
    return [[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [-2.0 * x - z, -1.0 + 6.0 * y, -x]]


def lyapunov_max(a=-0.01, dt=0.01, steps=8000, burn=2000):
    x = [0.0, 0.1, 0.1]
    v = [1.0, 0.0, 0.0]

    def step(s, u):
        def mv(J, vec):
            return [sum(J[i][j] * vec[j] for j in range(3)) for i in range(3)]
        def add(p, q, h):
            return [pi + qi * h for pi, qi in zip(p, q)]
        k1 = f_wc(s, a=a); j1 = mv(jac_wc(s), u)
        s2 = add(s, k1, dt / 2); u2 = add(u, j1, dt / 2)
        k2 = f_wc(s2, a=a); j2 = mv(jac_wc(s2), u2)
        s3 = add(s, k2, dt / 2); u3 = add(u, j2, dt / 2)
        k3 = f_wc(s3, a=a); j3 = mv(jac_wc(s3), u3)
        s4 = add(s, k3, dt); u4 = add(u, j3, dt)
        k4 = f_wc(s4, a=a); j4 = mv(jac_wc(s4), u4)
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
    for a_val in (-0.005, -0.01, -0.02):
        # Equilibrium check: y=0, z=0 => -x^2 + a = 0 => x^2 = a < 0 => 0 real equilibria
        assert a_val < 0.0
        l1, mr = lyapunov_max(a=a_val)
        assert l1 > 0.02 and mr < 20.0, f"Unexpected regime a={a_val}: l1={l1}, mr={mr}"
        print(f"Wang-Chen (2012) a={a_val}: equilibria=0 lambda1={l1:.5f} maxR={mr:.3f}")
