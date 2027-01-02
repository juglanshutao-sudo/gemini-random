#!/usr/bin/env python3
"""QR Variational Lyapunov Spectrum Verifier (lambda1, lambda2) for 4D Coupled Hyperchaotic System."""
import math
import numpy as np

def rk4_4d_lyapunov_qr(r, a=35.0, b=3.0, c=12.0, d=7.0, y0=(1.0, 1.0, 1.0, 1.0), dt=0.005, steps=16000, trans=4000):
    def f(s):
        x, y, z, w = s
        return np.array([a * (y - x) + w, d * x - x * z + c * y, x * y - b * z, y * z + r * w], dtype=float)

    def jac(s):
        x, y, z, w = s
        return np.array([
            [-a, a, 0.0, 1.0],
            [d - z, c, -x, 0.0],
            [y, x, -b, 0.0],
            [0.0, z, y, r],
        ], dtype=float)

    def step_state(s, h):
        k1 = f(s)
        k2 = f(s + 0.5 * h * k1)
        k3 = f(s + 0.5 * h * k2)
        k4 = f(s + h * k3)
        return s + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

    def step_joint(s, Q, h):
        k1s = f(s); k1q = jac(s) @ Q
        s2 = s + 0.5 * h * k1s; Q2 = Q + 0.5 * h * k1q
        k2s = f(s2); k2q = jac(s2) @ Q2
        s3 = s + 0.5 * h * k2s; Q3 = Q + 0.5 * h * k2q
        k3s = f(s3); k3q = jac(s3) @ Q3
        s4 = s + h * k3s; Q4 = Q + h * k3q
        k4s = f(s4); k4q = jac(s4) @ Q4
        return (
            s + (h / 6.0) * (k1s + 2.0 * k2s + 2.0 * k3s + k4s),
            Q + (h / 6.0) * (k1q + 2.0 * k2q + 2.0 * k3q + k4q),
        )

    s = np.array(y0, dtype=float)
    for _ in range(trans):
        s = step_state(s, dt)

    Q = np.eye(4, 2, dtype=float)
    lsum = np.zeros(2, dtype=float)
    max_r = 0.0
    qr_every = 4
    for i in range(steps):
        s, Q = step_joint(s, Q, dt)
        if (i + 1) % qr_every == 0:
            Q, R = np.linalg.qr(Q)
            lsum += np.log(np.abs(np.diag(R)))
        rad = float(np.linalg.norm(s))
        if rad > max_r:
            max_r = rad
    lam = lsum / (steps * dt)
    return float(lam[0]), float(lam[1]), max_r

if __name__ == "__main__":
    hyper_count = 0
    for r in [0.10, 0.25, 0.45]:
        l1, l2, mr = rk4_4d_lyapunov_qr(r)
        regime = "HYPERCHAOS (2 positive)" if (l1 > 0.01 and l2 > 0.01) else ("CHAOS (1 positive)" if l1 > 0.01 else "NON-CHAOTIC")
        assert math.isfinite(l1) and math.isfinite(l2) and l1 > 0.2 and mr < 400.0, f"Invalid regime at r={r}"
        if l1 > 0.01 and l2 > 0.01:
            hyper_count += 1
        print(f"r={r:.2f}: lambda1={l1:+.5f}, lambda2={l2:+.5f}, maxR={mr:.4f} [{regime}]")
    assert hyper_count >= 1, "Expected at least one verified hyperchaotic regime"
    print("P14 4D HYPERCHAOS QR VERIFY PASS")
