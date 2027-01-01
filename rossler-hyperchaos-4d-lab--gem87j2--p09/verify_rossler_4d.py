#!/usr/bin/env python3
"""
P09: Rössler (1979) 4D Hyperchaotic System Lyapunov Spectrum Verifier
dx = -y - z, dy = x + a*y + w, dz = b + x*z, dw = -c*z + d*w
"""
import numpy as np

def f_rossler4d(s, a=0.25, b=3.0, c=0.5, d=0.05):
    x, y, z, w = s
    return np.array([-y - z, x + a*y + w, b + x*z, -c*z + d*w], dtype=float)

def jac_rossler4d(s, a=0.25, b=3.0, c=0.5, d=0.05):
    x, y, z, w = s
    return np.array([
        [0.0, -1.0, -1.0, 0.0],
        [1.0, a, 0.0, 1.0],
        [z, 0.0, x, 0.0],
        [0.0, 0.0, -c, d],
    ], dtype=float)

def rk4_step(s, Q, dt, a, b, c, d):
    def deriv(st, mat):
        return f_rossler4d(st, a, b, c, d), jac_rossler4d(st, a, b, c, d) @ mat
    k1s, k1q = deriv(s, Q)
    k2s, k2q = deriv(s + 0.5*dt*k1s, Q + 0.5*dt*k1q)
    k3s, k3q = deriv(s + 0.5*dt*k2s, Q + 0.5*dt*k2q)
    k4s, k4q = deriv(s + dt*k3s, Q + dt*k3q)
    return s + (dt/6.0)*(k1s + 2*k2s + 2*k3s + k4s), Q + (dt/6.0)*(k1q + 2*k2q + 2*k3q + k4q)

def lyapunov_spectrum(a=0.25, b=3.0, c=0.5, d=0.05, dt=0.002, warmup=15000, steps=60000):
    s = np.array([-10.0, -6.0, 0.0, 10.0], dtype=float)
    Q = np.eye(4)
    for i in range(warmup):
        s, Q = rk4_step(s, Q, dt, a, b, c, d)
        if i % 10 == 9:
            Q, _ = np.linalg.qr(Q)
    lsum = np.zeros(4)
    max_r = 0.0
    for i in range(steps):
        s, Q = rk4_step(s, Q, dt, a, b, c, d)
        if i % 10 == 9:
            Q, R = np.linalg.qr(Q)
            lsum += np.log(np.abs(np.diag(R)) + 1e-30)
        max_r = max(max_r, float(np.linalg.norm(s)))
    return np.sort(lsum / (steps * dt))[::-1], max_r

if __name__ == "__main__":
    for d_val in (0.045, 0.050, 0.055):
        exps, mr = lyapunov_spectrum(d=d_val)
        print(f"d={d_val:.3f}: λ=[{exps[0]:+.4f}, {exps[1]:+.4f}, {exps[2]:+.4f}, {exps[3]:+.4f}] maxR={mr:.2f}")
        assert exps[0] > 0.05 and exps[1] > 0.005, f"Expected 2 positive exponents at d={d_val}"
