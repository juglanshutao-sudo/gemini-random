#!/usr/bin/env python3
"""Kuramoto (1975) N-oscillator synchronization order parameter R(K) verifier."""
import math, random

def simulate_kuramoto(K, N=60, steps=1200, dt=0.05, seed=8014):
    rng = random.Random(seed)
    omega = [rng.gauss(0.0, 1.0) for _ in range(N)]
    theta = [rng.uniform(0, 2 * math.pi) for _ in range(N)]
    r_tail = []
    for s in range(steps):
        cx = sum(math.cos(t) for t in theta) / N
        sy = sum(math.sin(t) for t in theta) / N
        R = math.hypot(cx, sy)
        psi = math.atan2(sy, cx)
        if s >= steps - 300:
            r_tail.append(R)
        theta = [(theta[i] + dt * (omega[i] + K * R * math.sin(psi - theta[i]))) % (2 * math.pi) for i in range(N)]
    mean_r = sum(r_tail) / len(r_tail)
    print(f"K={K:.2f}: mean_R={mean_r:.4f} (theory K_c=sqrt(8/pi)~=1.5958)")
    return mean_r

if __name__ == "__main__":
    r_low = simulate_kuramoto(0.5)
    r_mid = simulate_kuramoto(2.0)
    r_high = simulate_kuramoto(4.0)
    assert r_low < 0.35 and r_mid > 0.50 and r_high > 0.85
    print("KURAMOTO VERIFIER PASS")
