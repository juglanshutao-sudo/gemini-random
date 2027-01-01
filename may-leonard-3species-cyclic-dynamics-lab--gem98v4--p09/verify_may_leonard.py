#!/usr/bin/env python3
"""RK4 verifier for May-Leonard (1975) 3-species cyclic competition heteroclinic cycle."""
import math

def deriv(s, alpha, beta):
    x1, x2, x3 = s
    return (
        x1 * (1.0 - x1 - alpha * x2 - beta * x3),
        x2 * (1.0 - beta * x1 - x2 - alpha * x3),
        x3 * (1.0 - alpha * x1 - beta * x2 - x3),
    )

def rk4_step(s, alpha, beta, dt):
    k1 = deriv(s, alpha, beta)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(3)), alpha, beta)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(3)), alpha, beta)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(3)), alpha, beta)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(3))

if __name__ == "__main__":
    for alpha, beta in [(0.75, 1.50), (0.80, 1.60), (0.60, 1.80)]:
        s = (0.45, 0.30, 0.25)
        dt = 0.02
        peaks = []
        prev_dom = -1
        min_sum, max_sum = 999.0, 0.0
        for step in range(8000):
            s = rk4_step(s, alpha, beta, dt)
            assert all(v > 0.0 and math.isfinite(v) for v in s), f"Positivity broken at {step}"
            tot = sum(s)
            min_sum = min(min_sum, tot); max_sum = max(max_sum, tot)
            dom = max(range(3), key=lambda i: s[i])
            if dom != prev_dom:
                peaks.append((step * dt, dom))
                prev_dom = dom
        # Heteroclinic slowing: dwell times strictly grow once on cycle
        dwells = [peaks[i+1][0] - peaks[i][0] for i in range(len(peaks)-1)]
        assert len(dwells) >= 4 and dwells[-1] > dwells[1], f"Expected heteroclinic slowing, dwells={dwells}"
        print(f"alpha={alpha:.2f}, beta={beta:.2f} (a+b={alpha+beta:.2f}>2): switches={len(peaks)}, dwell_growth={dwells[1]:.2f}->{dwells[-1]:.2f}, sum_range=[{min_sum:.3f},{max_sum:.3f}]")
