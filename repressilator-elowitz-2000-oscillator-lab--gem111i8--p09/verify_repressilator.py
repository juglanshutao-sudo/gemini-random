#!/usr/bin/env python3
"""RK4 limit-cycle period & amplitude verifier for Elowitz-Leibler (2000) 6D Repressilator."""
import math


def deriv(s, alpha, alpha0, beta, n):
    m1, m2, m3, p1, p2, p3 = s
    dm1 = -m1 + alpha / (1.0 + p3 ** n) + alpha0
    dm2 = -m2 + alpha / (1.0 + p1 ** n) + alpha0
    dm3 = -m3 + alpha / (1.0 + p2 ** n) + alpha0
    dp1 = -beta * (p1 - m1)
    dp2 = -beta * (p2 - m2)
    dp3 = -beta * (p3 - m3)
    return (dm1, dm2, dm3, dp1, dp2, dp3)


def rk4_step(s, dt, alpha, alpha0, beta, n):
    k1 = deriv(s, alpha, alpha0, beta, n)
    s2 = tuple(s[i] + 0.5 * dt * k1[i] for i in range(6))
    k2 = deriv(s2, alpha, alpha0, beta, n)
    s3 = tuple(s[i] + 0.5 * dt * k2[i] for i in range(6))
    k3 = deriv(s3, alpha, alpha0, beta, n)
    s4 = tuple(s[i] + dt * k3[i] for i in range(6))
    k4 = deriv(s4, alpha, alpha0, beta, n)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(6))


def analyze(alpha, alpha0=0.2, beta=5.0, n=2.5, dt=0.02, steps=12000):
    s = (0.5, 0.1, 0.1, 0.2, 0.1, 0.1)
    p1_vals = []
    for k in range(steps):
        s = rk4_step(s, dt, alpha, alpha0, beta, n)
        if k >= 4000:
            p1_vals.append(s[3])
    lo, hi = min(p1_vals), max(p1_vals)
    amp = hi - lo
    peaks = [i for i in range(1, len(p1_vals) - 1) if p1_vals[i] > p1_vals[i - 1] and p1_vals[i] >= p1_vals[i + 1] and p1_vals[i] > lo + 0.6 * amp]
    period = ((peaks[-1] - peaks[0]) * dt / (len(peaks) - 1)) if len(peaks) >= 2 else 0.0
    return amp, period, hi


if __name__ == "__main__":
    for alpha in (50.0, 216.0, 500.0):
        amp, period, hi = analyze(alpha)
        print(f"alpha={alpha:5.1f}: amp={amp:.4f}, period={period:.4f}, max_p1={hi:.4f}")
        assert amp > 5.0 and period > 1.0
    print("REPRESSILATOR VERIFIER PASS")
