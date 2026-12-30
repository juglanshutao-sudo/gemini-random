"""Charged Particle Lorentz Force Boris Symplectic Pusher & Magnetic Mirror Engine."""
from __future__ import annotations

import numpy as np


def boris_step(x: np.ndarray, v: np.ndarray, E: np.ndarray, B: np.ndarray, q_over_m: float, dt: float):
    """Volume-preserving Boris leapfrog step for dv/dt = (q/m)(E + v x B)."""
    half_qm_dt = 0.5 * q_over_m * dt
    v_minus = v + half_qm_dt * E
    t = half_qm_dt * B
    t_mag2 = float(np.dot(t, t))
    s = 2.0 * t / (1.0 + t_mag2)
    v_prime = v_minus + np.cross(v_minus, t)
    v_plus = v_minus + np.cross(v_prime, s)
    v_new = v_plus + half_qm_dt * E
    x_new = x + dt * v_new
    return x_new, v_new


def magnetic_mirror_B(x: np.ndarray, B0: float = 1.0, alpha: float = 0.25) -> np.ndarray:
    """Axisymmetric divergence-free (div B = 0) magnetic mirror bottle around z-axis:
    B_z = B0 * (1 + alpha * z^2), B_r = -B0 * alpha * z * r.
    """
    rx, ry, z = float(x[0]), float(x[1]), float(x[2])
    bz = B0 * (1.0 + alpha * z * z)
    bx = -B0 * alpha * z * rx
    by = -B0 * alpha * z * ry
    return np.array([bx, by, bz], dtype=np.float64)


def simulate_boris(x0, v0, E_fn, B_fn, q_over_m: float = 1.0, dt: float = 0.02, steps: int = 500):
    x = np.asarray(x0, dtype=np.float64).copy()
    v = np.asarray(v0, dtype=np.float64).copy()
    xs = [x.copy()]
    ke = [0.5 * float(np.dot(v, v))]
    for _ in range(steps):
        x, v = boris_step(x, v, E_fn(x), B_fn(x), q_over_m, dt)
        xs.append(x.copy())
        ke.append(0.5 * float(np.dot(v, v)))
    return np.array(xs), np.array(ke)
