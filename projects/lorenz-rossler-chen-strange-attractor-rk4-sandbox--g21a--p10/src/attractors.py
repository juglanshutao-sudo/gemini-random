"""RK4 chaotic attractor integrator & physical-time Benettin Lyapunov estimator (V2)."""

from __future__ import annotations

import numpy as np

SYSTEMS = ("lorenz", "rossler", "chen")


def deriv(state: np.ndarray, system: str) -> np.ndarray:
    x, y, z = float(state[0]), float(state[1]), float(state[2])
    if system == "lorenz":
        return np.array([10.0 * (y - x), x * (28.0 - z) - y, x * y - (8.0 / 3.0) * z])
    if system == "rossler":
        return np.array([-y - z, x + 0.2 * y, 0.2 + z * (x - 5.7)])
    if system == "chen":
        return np.array([35.0 * (y - x), -7.0 * x - x * z + 28.0 * y, x * y - 3.0 * z])
    raise ValueError(f"Unknown system: {system}")


def rk4_step(state: np.ndarray, dt: float, system: str) -> np.ndarray:
    k1 = deriv(state, system)
    k2 = deriv(state + 0.5 * dt * k1, system)
    k3 = deriv(state + 0.5 * dt * k2, system)
    k4 = deriv(state + dt * k3, system)
    return state + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def integrate_attractor(system: str = "lorenz", dt: float = 0.01, steps: int = 2000, y0=None) -> np.ndarray:
    if system not in SYSTEMS:
        raise ValueError(f"Unknown system: {system}")
    if dt <= 0 or steps < 1:
        raise ValueError("dt must be > 0 and steps >= 1")
    s = np.array(y0 if y0 is not None else [1.0, 1.0, 1.0], dtype=np.float64)
    traj = np.empty((steps, 3), dtype=np.float64)
    for i in range(steps):
        traj[i] = s
        s = rk4_step(s, dt, system)
    return traj


def estimate_lyapunov(system: str = "lorenz", dt: float = 0.01, steps: int = 6000, transient_time: float = 5.0, renorm_every: int = 10) -> float:
    if system not in SYSTEMS:
        raise ValueError(f"Unknown system: {system}")
    if dt <= 0 or renorm_every < 1 or steps < renorm_every:
        raise ValueError("Invalid integration parameters")
    d0 = 1e-8
    x = np.array([1.0, 1.0, 1.0], dtype=np.float64)
    warm_steps = max(50, int(round(transient_time / dt)))
    for _ in range(warm_steps):
        x = rk4_step(x, dt, system)
    y = x + np.array([d0, 0.0, 0.0])
    acc = 0.0
    n_renorm = 0
    for i in range(1, steps + 1):
        x = rk4_step(x, dt, system)
        y = rk4_step(y, dt, system)
        if i % renorm_every == 0:
            diff = y - x
            dist = float(np.linalg.norm(diff))
            if dist > 0.0:
                acc += float(np.log(dist / d0))
                y = x + (d0 / dist) * diff
                n_renorm += 1
    return float(acc / max(n_renorm * renorm_every * dt, 1e-12))
