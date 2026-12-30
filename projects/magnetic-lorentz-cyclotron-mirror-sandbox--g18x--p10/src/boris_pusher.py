"""Charged Particle Lorentz Force Boris Symplectic Pusher (V2 — Half-Step Init & Validation)."""
from __future__ import annotations

import math
import numpy as np


def boris_step(x: np.ndarray, v: np.ndarray, E: np.ndarray, B: np.ndarray, q_over_m: float, dt: float):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be finite and positive")
    half_qm_dt = 0.5 * q_over_m * dt
    v_minus = v + half_qm_dt * E
    t = half_qm_dt * B
    s = 2.0 * t / (1.0 + float(np.dot(t, t)))
    v_prime = v_minus + np.cross(v_minus, t)
    v_plus = v_minus + np.cross(v_prime, s)
    v_new = v_plus + half_qm_dt * E
    x_new = x + dt * v_new
    return x_new, v_new


def magnetic_mirror_B(x: np.ndarray, B0: float = 1.0, alpha: float = 0.25) -> np.ndarray:
    rx, ry, z = float(x[0]), float(x[1]), float(x[2])
    return np.array([-B0 * alpha * z * rx, -B0 * alpha * z * ry, B0 * (1.0 + alpha * z * z)], dtype=np.float64)


def simulate_boris(x0, v0, E_fn, B_fn, q_over_m: float = 1.0, dt: float = 0.02, steps: int = 500):
    if not math.isfinite(dt) or dt <= 0 or steps < 0:
        raise ValueError("dt must be > 0 and steps >= 0")
    x = np.asarray(x0, dtype=np.float64).copy()
    v = np.asarray(v0, dtype=np.float64).copy()
    # Standard Boris leapfrog initialization: push v back by -dt/2
    _, v_half = boris_step(x, v, E_fn(x), B_fn(x), -q_over_m, 0.5 * dt)
    v = v_half
    xs = [x.copy()]
    ke = [0.5 * float(np.dot(v, v))]
    for _ in range(steps):
        x, v = boris_step(x, v, E_fn(x), B_fn(x), q_over_m, dt)
        xs.append(x.copy())
        ke.append(0.5 * float(np.dot(v, v)))
    return np.array(xs), np.array(ke)
