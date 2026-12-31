#!/usr/bin/env python3
"""RK4 integrator & Benettin maximal Lyapunov exponent verifier for Smooth Cubic 4D Memristive Chua Circuit."""
from __future__ import annotations
import math

def rk4_step(state: tuple[float, float, float, float], dt: float, alpha: float, beta: float, a: float, b: float):
    def f(s):
        x, y, z, w = s
        W = a + 3.0 * b * w * w
        dx = alpha * (y - x - W * x)
        dy = x - y + z
        dz = -beta * y
        dw = x
        return (dx, dy, dz, dw)
    k1 = f(state)
    k2 = f(tuple(state[i] + 0.5 * dt * k1[i] for i in range(4)))
    k3 = f(tuple(state[i] + 0.5 * dt * k2[i] for i in range(4)))
    k4 = f(tuple(state[i] + dt * k3[i] for i in range(4)))
    return tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4))

def benettin_mle(alpha: float, beta: float, a: float, b: float, dt: float = 0.005, trans: int = 10000, steps: int = 40000, renorm: int = 10):
    s = (0.1, 0.0, 0.0, 0.0)
    for _ in range(trans):
        s = rk4_step(s, dt, alpha, beta, a, b)
    eps = 1e-7
    s2 = (s[0] + eps, s[1], s[2], s[3])
    acc = 0.0
    cnt = 0
    max_r = 0.0
    w_min, w_max = s[3], s[3]
    for i in range(1, steps + 1):
        s = rk4_step(s, dt, alpha, beta, a, b)
        s2 = rk4_step(s2, dt, alpha, beta, a, b)
        r = math.sqrt(sum(v * v for v in s))
        if r > max_r:
            max_r = r
        if s[3] < w_min: w_min = s[3]
        if s[3] > w_max: w_max = s[3]
        if i % renorm == 0:
            d = math.sqrt(sum((s2[j] - s[j]) ** 2 for j in range(4)))
            if d > 0:
                acc += math.log(d / eps)
                s2 = tuple(s[j] + (s2[j] - s[j]) * (eps / d) for j in range(4))
                cnt += 1
    return acc / (cnt * renorm * dt), max_r, w_min, w_max

def main() -> None:
    presets = [
        ("Double-Scroll Chaos (alpha=10.0, beta=14.87, a=-1.27, b=0.05)", 10.0, 14.87, -1.27, 0.05),
        ("Strong Memristor Chaos (alpha=10.0, beta=13.0, a=-1.27, b=0.05)", 10.0, 13.0, -1.27, 0.05),
        ("Classic Chua-Memristor (alpha=9.0, beta=14.286, a=-1.27, b=0.05)", 9.0, 14.286, -1.27, 0.05),
    ]
    for name, alpha, beta, a, b in presets:
        lam, max_r, w_min, w_max = benettin_mle(alpha, beta, a, b)
        assert math.isfinite(lam) and 0.1 < lam < 2.0, f"{name} unexpected MLE: {lam}"
        assert 2.0 < max_r < 30.0, f"{name} unbounded or collapsed: maxR={max_r}"
        assert w_min < -1.5 and w_max > 1.5, f"{name} flux w did not traverse cubic nonlinearity: [{w_min}, {w_max}]"
        print(f"[PASS] {name}: lambda1={lam:+.5f}, maxR={max_r:.3f}, w=[{w_min:.2f}, {w_max:.2f}]")

if __name__ == "__main__":
    main()
