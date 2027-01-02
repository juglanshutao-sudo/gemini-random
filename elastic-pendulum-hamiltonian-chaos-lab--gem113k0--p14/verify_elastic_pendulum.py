#!/usr/bin/env python3
"""Verify 4D Elastic Pendulum Hamiltonian energy conservation & chaotic Lyapunov exponent."""
import math
import numpy as np

# Dimensionless m=1, g=1, l0=1; state = [r, theta, pr, ptheta]
def hamiltonian(s, k=4.0):
    r, th, pr, pth = s
    return 0.5 * pr * pr + 0.5 * (pth * pth) / (r * r) + 0.5 * k * (r - 1.0) ** 2 - r * math.cos(th)

def rhs(s, k=4.0):
    r, th, pr, pth = s
    dr = pr
    dth = pth / (r * r)
    dpr = (pth * pth) / (r * r * r) - k * (r - 1.0) + math.cos(th)
    dpth = -r * math.sin(th)
    return np.array([dr, dth, dpr, dpth], dtype=float)

def rk4(s, dt, k):
    k1 = rhs(s, k)
    k2 = rhs(s + 0.5 * dt * k1, k)
    k3 = rhs(s + 0.5 * dt * k2, k)
    k4 = rhs(s + dt * k3, k)
    return s + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

def run_check(k=4.0, th0=1.2, r0=1.35, dt=0.005, steps=30000):
    s = np.array([r0, th0, 0.0, 0.0], dtype=float)
    eps = 1e-7
    sp = s + np.array([eps, 0.0, 0.0, 0.0])
    H0 = hamiltonian(s, k)
    max_dH = 0.0
    lyap_sum = 0.0
    for i in range(1, steps + 1):
        s = rk4(s, dt, k)
        sp = rk4(sp, dt, k)
        max_dH = max(max_dH, abs(hamiltonian(s, k) - H0))
        if i % 20 == 0:
            diff = sp - s
            dist = float(np.linalg.norm(diff))
            lyap_sum += math.log(dist / eps)
            sp = s + diff * (eps / dist)
    l1 = lyap_sum / (steps * dt)
    return H0, max_dH, l1

if __name__ == "__main__":
    for k_val, th0 in ((4.0, 1.2), (4.0, 1.8), (3.5, 1.5)):
        H0, max_dH, l1 = run_check(k=k_val, th0=th0)
        print(f"k={k_val:.1f}, th0={th0:.1f}: H0={H0:+.5f}, max|dH|={max_dH:.2e}, λ1={l1:+.5f}")
        assert max_dH < 1e-7, f"Energy drift too large: {max_dH}"
        assert l1 > 0.005, f"Expected chaotic positive LE, got {l1}"
    print("ELASTIC PENDULUM HAMILTONIAN VERIFIER PASS")
