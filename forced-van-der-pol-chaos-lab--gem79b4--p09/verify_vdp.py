#!/usr/bin/env python3
"""RK4 integrator & Benettin maximal Lyapunov exponent verifier for Forced Van der Pol oscillator."""
from __future__ import annotations
import math

def rk4_step(x: float, y: float, t: float, dt: float, mu: float, A: float, w: float) -> tuple[float, float]:
    def f(x_, y_, t_):
        return y_, mu * (1.0 - x_ * x_) * y_ - x_ + A * math.sin(w * t_)
    k1x, k1y = f(x, y, t)
    k2x, k2y = f(x + 0.5*dt*k1x, y + 0.5*dt*k1y, t + 0.5*dt)
    k3x, k3y = f(x + 0.5*dt*k2x, y + 0.5*dt*k2y, t + 0.5*dt)
    k4x, k4y = f(x + dt*k3x, y + dt*k3y, t + dt)
    return (
        x + (dt/6.0)*(k1x + 2*k2x + 2*k3x + k4x),
        y + (dt/6.0)*(k1y + 2*k2y + 2*k3y + k4y),
    )

def benettin_mle(mu: float, A: float, w: float, dt: float = 0.005, steps: int = 30000, renorm: int = 10) -> tuple[float, float]:
    x, y, t = 0.2, 0.0, 0.0
    for _ in range(4000):
        x, y = rk4_step(x, y, t, dt, mu, A, w)
        t += dt
    eps = 1e-7
    x2, y2 = x + eps, y
    acc = 0.0
    max_r = 0.0
    cnt = 0
    for i in range(1, steps + 1):
        x, y = rk4_step(x, y, t, dt, mu, A, w)
        x2, y2 = rk4_step(x2, y2, t, dt, mu, A, w)
        t += dt
        r = math.hypot(x, y)
        if r > max_r:
            max_r = r
        if i % renorm == 0:
            d = math.hypot(x2 - x, y2 - y)
            if d > 0:
                acc += math.log(d / eps)
                x2 = x + (x2 - x) * (eps / d)
                y2 = y + (y2 - y) * (eps / d)
                cnt += 1
    return acc / (cnt * renorm * dt), max_r

def main() -> None:
    presets = [
        ("Shaw-Chaos (mu=5.0, A=5.0, w=2.465)", 5.0, 5.0, 2.465, True),
        ("Strong-Chaos (mu=5.0, A=5.0, w=2.466)", 5.0, 5.0, 2.466, True),
        ("Phase-Locked-Window (mu=5.0, A=5.0, w=2.460)", 5.0, 5.0, 2.460, False),
    ]
    for name, mu, A, w, expect_pos in presets:
        lam, max_r = benettin_mle(mu, A, w)
        assert math.isfinite(lam) and max_r < 50.0
        if expect_pos:
            assert lam > 0.02, f"{name} expected positive chaos, got {lam}"
        else:
            assert lam < 0.0, f"{name} expected negative periodic MLE, got {lam}"
        print(f"[PASS] {name}: lambda1={lam:+.5f}, maxR={max_r:.3f}")

if __name__ == "__main__":
    main()
