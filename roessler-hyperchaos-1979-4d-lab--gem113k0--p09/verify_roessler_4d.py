#!/usr/bin/env python3
"""Coupled RK4 + QR Gram-Schmidt Lyapunov spectrum verifier for Rossler (1979) 4D hyperchaos."""
import numpy as np

def f(s, a=0.25, b=3.0, c=0.5, d=0.05):
    x, y, z, w = s
    return np.array([-y - z, x + a * y + w, b + x * z, -c * z + d * w], dtype=float)

def jac(s, a=0.25, b=3.0, c=0.5, d=0.05):
    x, y, z, w = s
    return np.array([
        [0.0, -1.0, -1.0, 0.0],
        [1.0, a, 0.0, 1.0],
        [z, 0.0, x, 0.0],
        [0.0, 0.0, -c, d],
    ], dtype=float)

def rk4_step(s, dt, a, b, c, d):
    k1 = f(s, a, b, c, d)
    k2 = f(s + 0.5 * dt * k1, a, b, c, d)
    k3 = f(s + 0.5 * dt * k2, a, b, c, d)
    k4 = f(s + dt * k3, a, b, c, d)
    return s + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

def rk4_coupled_step(s, Q, dt, a, b, c, d):
    k1_s = f(s, a, b, c, d)
    k1_Q = jac(s, a, b, c, d) @ Q

    s2 = s + 0.5 * dt * k1_s
    Q2 = Q + 0.5 * dt * k1_Q
    k2_s = f(s2, a, b, c, d)
    k2_Q = jac(s2, a, b, c, d) @ Q2

    s3 = s + 0.5 * dt * k2_s
    Q3 = Q + 0.5 * dt * k2_Q
    k3_s = f(s3, a, b, c, d)
    k3_Q = jac(s3, a, b, c, d) @ Q3

    s4 = s + dt * k3_s
    Q4 = Q + dt * k3_Q
    k4_s = f(s4, a, b, c, d)
    k4_Q = jac(s4, a, b, c, d) @ Q4

    s_next = s + (dt / 6.0) * (k1_s + 2 * k2_s + 2 * k3_s + k4_s)
    Q_next = Q + (dt / 6.0) * (k1_Q + 2 * k2_Q + 2 * k3_Q + k4_Q)
    return s_next, Q_next

def lyapunov_spectrum(a=0.25, b=3.0, c=0.5, d=0.05, dt=0.005, warmup=8000, steps=24000):
    s = np.array([-20.0, 0.0, 0.0, 15.0], dtype=float)
    max_r = 0.0
    for _ in range(warmup):
        s = rk4_step(s, dt, a, b, c, d)
    Q = np.eye(4)
    lsum = np.zeros(4)
    div_sum = 0.0
    for i in range(steps):
        div_sum += a + s[0] + d
        s, Q = rk4_coupled_step(s, Q, dt, a, b, c, d)
        max_r = max(max_r, float(np.linalg.norm(s)))
        if (i + 1) % 20 == 0:
            Q, R = np.linalg.qr(Q)
            lsum += np.log(np.abs(np.diag(R)) + 1e-30)
    spec = lsum / (steps * dt)
    mean_div = div_sum / steps
    return spec, max_r, mean_div

if __name__ == "__main__":
    for d_val in (0.045, 0.050, 0.053):
        spec, max_r, mean_div = lyapunov_spectrum(d=d_val)
        liouville_err = abs(float(np.sum(spec)) - mean_div)
        print(
            f"d={d_val:.3f}: λ1={spec[0]:+.4f}, λ2={spec[1]:+.4f}, λ3={spec[2]:+.4f}, λ4={spec[3]:+.4f}, "
            f"maxR={max_r:.2f}, |Σλ−⟨div⟩|={liouville_err:.4f}"
        )
        assert np.all(np.isfinite(spec)) and max_r < 1000.0
        assert spec[0] > 0.05 and spec[1] > 0.01, f"Expected hyperchaos (2 positive LEs), got {spec}"
        assert liouville_err < 0.05, f"Liouville identity mismatch: {liouville_err}"
    print("P09 ROSSLER 4D HYPERCHAOS SELF-TEST PASS")
