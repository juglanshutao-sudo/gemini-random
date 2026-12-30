"""3D Chaotic Attractor RK4 Integrator & Benettin Largest Lyapunov Exponent Estimator (Lorenz, Rossler, Chen)."""
from __future__ import annotations

import math
import numpy as np


def lorenz_rhs(s: np.ndarray, sigma: float = 10.0, rho: float = 28.0, beta: float = 8.0 / 3.0) -> np.ndarray:
    x, y, z = s
    return np.array([sigma * (y - x), x * (rho - z) - y, x * y - beta * z], dtype=np.float64)


def rossler_rhs(s: np.ndarray, a: float = 0.2, b: float = 0.2, c: float = 5.7) -> np.ndarray:
    x, y, z = s
    return np.array([-y - z, x + a * y, b + z * (x - c)], dtype=np.float64)


def chen_rhs(s: np.ndarray, a: float = 35.0, b: float = 3.0, c: float = 28.0) -> np.ndarray:
    x, y, z = s
    return np.array([a * (y - x), (c - a) * x - x * z + c * y, x * y - b * z], dtype=np.float64)


SYSTEMS = {"lorenz": lorenz_rhs, "rossler": rossler_rhs, "chen": chen_rhs}


def rk4_step(fn, s: np.ndarray, dt: float) -> np.ndarray:
    k1 = fn(s)
    k2 = fn(s + 0.5 * dt * k1)
    k3 = fn(s + 0.5 * dt * k2)
    k4 = fn(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def integrate_attractor(system: str = "lorenz", s0=(1.0, 1.0, 1.0), dt: float = 0.01, steps: int = 2000) -> np.ndarray:
    if system not in SYSTEMS:
        raise ValueError(f"Unknown system: {system}")
    fn = SYSTEMS[system]
    traj = np.zeros((steps + 1, 3), dtype=np.float64)
    traj[0] = np.asarray(s0, dtype=np.float64)
    for i in range(steps):
        traj[i + 1] = rk4_step(fn, traj[i], dt)
    return traj


def estimate_lyapunov(system: str = "lorenz", dt: float = 0.01, steps: int = 4000, renorm_every: int = 10) -> float:
    fn = SYSTEMS[system]
    s = np.array([1.0, 1.0, 1.0], dtype=np.float64)
    for _ in range(500):
        s = rk4_step(fn, s, dt)
    d0 = 1e-7
    sp = s + np.array([d0, 0.0, 0.0])
    log_sum = 0.0
    n_renorm = steps // renorm_every
    for _ in range(n_renorm):
        for _ in range(renorm_every):
            s = rk4_step(fn, s, dt)
            sp = rk4_step(fn, sp, dt)
        diff = sp - s
        dist = float(np.linalg.norm(diff))
        log_sum += math.log(max(dist, 1e-15) / d0)
        sp = s + (diff / max(dist, 1e-15)) * d0
    return log_sum / (n_renorm * renorm_every * dt)
