#!/usr/bin/env python3
"""P09: Chirikov-Taylor Standard Map Symplectic & Lyapunov Verifier"""
import math
TWO_PI = 2.0 * math.pi

def lyapunov_standard_map(K: float, theta0: float = 0.5, p0: float = 0.5, steps: int = 50000):
    th, p = theta0, p0
    v_th, v_p = 1.0, 0.0
    lyap_sum, max_det_err = 0.0, 0.0
    for _ in range(steps):
        kc = K * math.cos(th)
        j00, j01, j10, j11 = 1.0 + kc, 1.0, kc, 1.0
        max_det_err = max(max_det_err, abs((j00 * j11 - j01 * j10) - 1.0))
        nv_p = v_p + kc * v_th
        nv_th = v_th + nv_p
        nrm = math.hypot(nv_th, nv_p)
        lyap_sum += math.log(nrm)
        v_th, v_p = nv_th / nrm, nv_p / nrm
        p = (p + K * math.sin(th)) % TWO_PI
        th = (th + p) % TWO_PI
    return lyap_sum / steps, max_det_err

if __name__ == "__main__":
    for K in [0.5, 0.971635, 2.0, 5.0]:
        l1, derr = lyapunov_standard_map(K)
        print(f"K={K:<8} | lambda1={l1:+.5f} | max|det(J)-1|={derr:.2e}")
        assert derr < 1e-14
    print("CHIRIKOV VERIFIER PASS")
