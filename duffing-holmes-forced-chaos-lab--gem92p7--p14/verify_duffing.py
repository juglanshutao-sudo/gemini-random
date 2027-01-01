#!/usr/bin/env python3
"""RK4 & Benettin LLE verification for Duffing-Holmes Forced Oscillator.
dx/dt = v
dv/dt = -delta*v + x - x^3 + gamma*cos(omega*t)
"""
import math

DELTA = 0.25
OMEGA = 1.0


def deriv(x, v, t, gamma):
    return v, -DELTA * v + x - x * x * x + gamma * math.cos(OMEGA * t)


def rk4_step(x, v, t, dt, gamma):
    k1x, k1v = deriv(x, v, t, gamma)
    k2x, k2v = deriv(x + 0.5 * dt * k1x, v + 0.5 * dt * k1v, t + 0.5 * dt, gamma)
    k3x, k3v = deriv(x + 0.5 * dt * k2x, v + 0.5 * dt * k2v, t + 0.5 * dt, gamma)
    k4x, k4v = deriv(x + dt * k3x, v + dt * k3v, t + dt, gamma)
    return (
        x + (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x),
        v + (dt / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v),
    )


def verify_preset(name, gamma, dt=0.01, warmup=8000, steps=25000):
    x, v, t = 0.1, 0.0, 0.0
    for _ in range(warmup):
        x, v = rk4_step(x, v, t, dt, gamma)
        t += dt
    eps = 1e-7
    px, pv = x + eps, v
    lle_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, v = rk4_step(x, v, t, dt, gamma)
        px, pv = rk4_step(px, pv, t, dt, gamma)
        t += dt
        r = math.hypot(x, v)
        if r > max_r:
            max_r = r
        dx, dv = px - x, pv - v
        d = math.hypot(dx, dv)
        assert math.isfinite(d) and d > 0.0 and max_r < 20.0
        lle_sum += math.log(d / eps)
        px = x + dx * (eps / d)
        pv = v + dv * (eps / d)
    lle = lle_sum / (steps * dt)
    print(f"{name} (gamma={gamma}): lambda1={lle:+.5f}, maxR={max_r:.3f}")
    assert lle > 0.02, f"Preset {name} not chaotic (lambda1={lle})"
    return lle, max_r


if __name__ == "__main__":
    for nm, g in [("Classic Double-Well", 0.30), ("Deep Chaos", 0.35), ("High-Drive Chaos", 0.38)]:
        verify_preset(nm, g)
    print("DUFFING-HOLMES CHAOS SELF-TEST PASS")
