#!/usr/bin/env python3
"""P14: Kapitza (1951) Vertically Driven Inverted Pendulum Stability Verifier (Batch 110 / gem110h7)."""
import math

# Equation of motion around inverted equilibrium (theta = pi):
# Let phi = theta - pi (deviation from upright):
# phi'' + gamma * phi' - (g/L + (A * omega^2 / L) * cos(omega * t)) * sin(phi) = 0
# Kapitza dynamic stabilization criterion: A * omega > sqrt(2 * g * L)

G = 9.81
L = 1.0
GAMMA = 0.35

def simulate(A, omega, phi0=0.18, t_end=12.0, dt=0.001):
    phi, v = phi0, 0.0
    t = 0.0
    steps = int(t_end / dt)
    max_dev_late = 0.0
    for s in range(steps):
        def acc(p, vel, tm):
            return -GAMMA * vel + (G / L + (A * omega * omega / L) * math.cos(omega * tm)) * math.sin(p)
        k1p, k1v = v, acc(phi, v, t)
        k2p, k2v = v + 0.5*dt*k1v, acc(phi + 0.5*dt*k1p, v + 0.5*dt*k1v, t + 0.5*dt)
        k3p, k3v = v + 0.5*dt*k2v, acc(phi + 0.5*dt*k2p, v + 0.5*dt*k2v, t + 0.5*dt)
        k4p, k4v = v + dt*k3v, acc(phi + dt*k3p, v + dt*k3v, t + dt)
        phi += dt * (k1p + 2*k2p + 2*k3p + k4p) / 6.0
        v += dt * (k1v + 2*k2v + 2*k3v + k4v) / 6.0
        t += dt
        if s > int(steps * 0.6):
            max_dev_late = max(max_dev_late, abs(phi))
    crit = math.sqrt(2 * G * L)
    return A * omega, crit, max_dev_late, abs(phi)

if __name__ == "__main__":
    for A, omega in [(0.05, 50.0), (0.10, 60.0), (0.12, 80.0)]:
        aw, crit, late_max, final_phi = simulate(A, omega)
        status = "STABILIZED" if late_max < 0.35 else "FELL_OVER"
        print(f"A={A:.2f}, w={omega:.0f}: A*w={aw:.2f} vs crit={crit:.2f} | late_max_phi={late_max:.4f} rad -> {status}")
