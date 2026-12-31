#!/usr/bin/env python3
"""RK4 + Benettin maximal Lyapunov verifier for Forced Van der Pol oscillator (Shaw 1981 / Parlitz 1987)."""
import math

def vdp_rhs(x, y, t, mu, A, omega):
    return y, mu * (1.0 - x * x) * y - x + A * math.cos(omega * t)

def rk4_step(x, y, t, dt, mu, A, omega):
    k1x, k1y = vdp_rhs(x, y, t, mu, A, omega)
    k2x, k2y = vdp_rhs(x + 0.5*dt*k1x, y + 0.5*dt*k1y, t + 0.5*dt, mu, A, omega)
    k3x, k3y = vdp_rhs(x + 0.5*dt*k2x, y + 0.5*dt*k2y, t + 0.5*dt, mu, A, omega)
    k4x, k4y = vdp_rhs(x + dt*k3x, y + dt*k3y, t + dt, mu, A, omega)
    return (
        x + (dt / 6.0) * (k1x + 2*k2x + 2*k3x + k4x),
        y + (dt / 6.0) * (k1y + 2*k2y + 2*k3y + k4y),
    )

def lyapunov_vdp(mu=8.53, A=1.2, omega=2.0*math.pi/10.0, dt=0.01, warmup=4000, steps=18000):
    x, y, t = 1.45, 0.0, 0.0
    for _ in range(warmup):
        x, y = rk4_step(x, y, t, dt, mu, A, omega)
        t += dt
    d0 = 1e-7
    x2, y2 = x + d0, y
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        x, y = rk4_step(x, y, t, dt, mu, A, omega)
        x2, y2 = rk4_step(x2, y2, t, dt, mu, A, omega)
        t += dt
        max_r = max(max_r, math.hypot(x, y))
        dist = math.hypot(x2 - x, y2 - y)
        if dist > 0:
            acc += math.log(dist / d0)
            s = d0 / dist
            x2, y2 = x + (x2 - x) * s, y + (y2 - y) * s
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    # Parlitz & Lauterborn (1987) chaotic regime: mu=8.53, A=1.2, omega=2*pi/10
    for mu in (8.50, 8.53, 8.56):
        lam, mr = lyapunov_vdp(mu=mu)
        print(f"Forced VdP mu={mu}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert math.isfinite(lam) and mr < 50.0
