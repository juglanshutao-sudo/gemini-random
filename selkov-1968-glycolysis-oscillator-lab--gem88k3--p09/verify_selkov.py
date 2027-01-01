#!/usr/bin/env python3
"""RK4 limit-cycle & Hopf bifurcation verifier for Sel'kov (1968) Glycolysis Oscillator."""
import math

def deriv(x, y, a, b):
    return (-x + a * y + x * x * y, b - a * y - x * x * y)

def rk4_step(x, y, a, b, dt):
    k1x, k1y = deriv(x, y, a, b)
    k2x, k2y = deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y, a, b)
    k3x, k3y = deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y, a, b)
    k4x, k4y = deriv(x + dt * k3x, y + dt * k3y, a, b)
    return x + dt * (k1x + 2 * k2x + 2 * k3x + k4x) / 6.0, y + dt * (k1y + 2 * k2y + 2 * k3y + k4y) / 6.0

def trace_jac(a, b):
    # Fixed point: x* = b, y* = b / (a + b^2); J = [[-1 + 2xy, a + x^2], [-2xy, -(a + x^2)]]
    return (2 * b * b / (a + b * b) - 1.0) - (a + b * b)

def run(a, b):
    x, y = b + 0.2, b / (a + b * b) + 0.1
    dt = 0.01
    for _ in range(15000):
        x, y = rk4_step(x, y, a, b, dt)
    xs = []
    for _ in range(6000):
        x, y = rk4_step(x, y, a, b, dt)
        xs.append(x)
    amp = max(xs) - min(xs)
    tr = trace_jac(a, b)
    print(f"a={a:.2f} b={b:.2f} | tr(J)={tr:+.5f} | x_amp={amp:.5f} | regime={'LIMIT_CYCLE' if amp > 0.05 else 'STABLE_FOCUS'}")
    return tr, amp

if __name__ == "__main__":
    t1, a1 = run(0.08, 0.30)  # stable focus (tr < 0)
    t2, a2 = run(0.08, 0.60)  # limit cycle (tr > 0)
    t3, a3 = run(0.08, 0.90)  # stable focus (tr < 0)
    assert t1 < 0 and a1 < 0.01
    assert t2 > 0 and a2 > 1.0
    assert t3 < 0 and a3 < 0.01
    print("SELKOV VERIFY PASS")
