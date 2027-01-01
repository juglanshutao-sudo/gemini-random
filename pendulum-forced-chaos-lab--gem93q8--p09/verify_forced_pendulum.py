#!/usr/bin/env python3
"""RK4 & Benettin max Lyapunov exponent verifier for the Forced Damped Pendulum."""
import math


def deriv(th, om, t, gamma=0.5, F=1.15, Omega=2.0 / 3.0):
    return om, -gamma * om - math.sin(th) + F * math.cos(Omega * t)


def rk4_step(th, om, t, dt, gamma, F, Omega):
    k1a, k1b = deriv(th, om, t, gamma, F, Omega)
    k2a, k2b = deriv(th + 0.5 * dt * k1a, om + 0.5 * dt * k1b, t + 0.5 * dt, gamma, F, Omega)
    k3a, k3b = deriv(th + 0.5 * dt * k2a, om + 0.5 * dt * k2b, t + 0.5 * dt, gamma, F, Omega)
    k4a, k4b = deriv(th + dt * k3a, om + dt * k3b, t + dt, gamma, F, Omega)
    return (
        th + (dt / 6.0) * (k1a + 2 * k2a + 2 * k3a + k4a),
        om + (dt / 6.0) * (k1b + 2 * k2b + 2 * k3b + k4b),
    )


def lyapunov(F, gamma=0.5, Omega=2.0 / 3.0, dt=0.02, warmup=4000, steps=18000):
    th, om, t = 0.2, 0.0, 0.0
    for _ in range(warmup):
        th, om = rk4_step(th, om, t, dt, gamma, F, Omega)
        t += dt
    eps = 1e-7
    th2, om2 = th + eps, om
    lsum, max_om = 0.0, 0.0
    for _ in range(steps):
        th, om = rk4_step(th, om, t, dt, gamma, F, Omega)
        th2, om2 = rk4_step(th2, om2, t, dt, gamma, F, Omega)
        t += dt
        max_om = max(max_om, abs(om))
        d = math.hypot(th2 - th, om2 - om)
        lsum += math.log(d / eps)
        if d > 1e-30:
            th2 = th + (th2 - th) * (eps / d)
            om2 = om + (om2 - om) * (eps / d)
    return lsum / (steps * dt), max_om


if __name__ == "__main__":
    for F in (1.15, 1.20, 1.50):
        lam, mom = lyapunov(F)
        print(f"F={F:.2f}: lambda1={lam:+.5f}, max|omega|={mom:.4f}")
