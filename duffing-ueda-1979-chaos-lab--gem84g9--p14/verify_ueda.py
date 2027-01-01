#!/usr/bin/env python3
"""P14: Ueda (1979) Forced Nonlinear Chaotic Oscillator Benettin Lyapunov Verifier."""
import math

def rhs(s, k=0.05, B=7.5):
    x, y, phi = s
    return [y, -k * y - x ** 3 + B * math.cos(phi), 1.0]

def rk4(s, dt, k, B):
    k1 = rhs(s, k, B)
    k2 = rhs([s[i] + 0.5 * dt * k1[i] for i in range(3)], k, B)
    k3 = rhs([s[i] + 0.5 * dt * k2[i] for i in range(3)], k, B)
    k4 = rhs([s[i] + dt * k3[i] for i in range(3)], k, B)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def benettin_lyap(B, k=0.05, dt=0.01, warm=4000, steps=18000):
    s = [1.0, 0.0, 0.0]
    for _ in range(warm):
        s = rk4(s, dt, k, B)
    eps = 1e-7
    p = [s[0] + eps, s[1], s[2]]
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, k, B)
        p = rk4(p, dt, k, B)
        d = math.sqrt((p[0] - s[0]) ** 2 + (p[1] - s[1]) ** 2)
        lsum += math.log(d / eps)
        p = [s[0] + eps * (p[0] - s[0]) / d, s[1] + eps * (p[1] - s[1]) / d, s[2]]
        maxr = max(maxr, math.hypot(s[0], s[1]))
    return lsum / (steps * dt), maxr

if __name__ == "__main__":
    for B in [7.0, 7.5, 8.0]:
        lam, mr = benettin_lyap(B)
        assert lam > 0.05 and mr < 25.0
        print(f"Ueda B={B:.1f}: lambda1={lam:+.5f}, maxR_xy={mr:.3f}")
