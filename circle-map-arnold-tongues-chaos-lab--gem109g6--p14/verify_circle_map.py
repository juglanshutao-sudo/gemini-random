#!/usr/bin/env python3
"""Numerical verifier for the Sine-Circle Map (Arnold Tongues & Chaos Transition)."""
import math


def circle_map_metrics(K, omega, n_trans=2000, n_eval=20000):
    th = 0.1234567
    for _ in range(n_trans):
        th = th + omega - (K / (2.0 * math.pi)) * math.sin(2.0 * math.pi * th)
    th0 = th
    lyap_sum = 0.0
    for _ in range(n_eval):
        deriv = abs(1.0 - K * math.cos(2.0 * math.pi * th))
        lyap_sum += math.log(max(deriv, 1e-15))
        th = th + omega - (K / (2.0 * math.pi)) * math.sin(2.0 * math.pi * th)
    return lyap_sum / n_eval, (th - th0) / n_eval


def verify():
    # 1. Mode-locked 1/2 Arnold tongue
    l1, w1 = circle_map_metrics(0.8, 0.5)
    assert l1 < -0.1 and abs(w1 - 0.5) < 1e-4, f"Expected 1/2 tongue, got lyap={l1}, w={w1}"
    print(f"PASS Mode-locked (K=0.8, Omega=0.5): lyap={l1:+.5f}, winding={w1:.5f}")

    # 2. Critical golden-mean quasiperiodic regime (K=1.0)
    phi_inv = (math.sqrt(5.0) - 1.0) / 2.0
    l2, w2 = circle_map_metrics(1.0, phi_inv)
    assert abs(l2) < 0.05, f"Expected critical near-zero Lyapunov, got {l2}"
    print(f"PASS Critical (K=1.0, Omega=phi^-1): lyap={l2:+.5f}, winding={w2:.5f}")

    # 3. Supercritical chaotic regime 1 (K=3.5, Omega=0.37)
    l3, w3 = circle_map_metrics(3.5, 0.37)
    assert l3 > 0.1, f"Expected chaotic lyap > 0.1, got {l3}"
    print(f"PASS Chaotic-1 (K=3.5, Omega=0.37): lyap={l3:+.5f}, winding={w3:.5f}")

    # 4. Supercritical strongly chaotic regime 2 (K=4.2, Omega=0.29)
    l4, w4 = circle_map_metrics(4.2, 0.29)
    assert l4 > 0.5, f"Expected strongly chaotic lyap > 0.5, got {l4}"
    print(f"PASS Chaotic-2 (K=4.2, Omega=0.29): lyap={l4:+.5f}, winding={w4:.5f}")


if __name__ == "__main__":
    verify()
