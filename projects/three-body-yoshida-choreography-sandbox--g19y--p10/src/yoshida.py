"""Planar 3-Body Gravitational Choreography: 4th-Order Symplectic Yoshida Integrator."""
from __future__ import annotations

import math
import numpy as np

CBRT2 = 2.0 ** (1.0 / 3.0)
W1 = 1.0 / (2.0 - CBRT2)
W0 = -CBRT2 / (2.0 - CBRT2)
C_COEFFS = (0.5 * W1, 0.5 * (W0 + W1), 0.5 * (W0 + W1), 0.5 * W1)
D_COEFFS = (W1, W0, W1)


def figure8_initial_state() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chenciner-Montgomery (2000) planar figure-8 three-body choreography (G=1, m=1)."""
    q = np.array([
        [-0.97000436, 0.24308753],
        [0.97000436, -0.24308753],
        [0.0, 0.0],
    ], dtype=np.float64)
    v3 = np.array([-0.93240737, -0.86473146], dtype=np.float64)
    v = np.array([-0.5 * v3, -0.5 * v3, v3], dtype=np.float64)
    m = np.ones(3, dtype=np.float64)
    return q, v, m


def accel(q: np.ndarray, m: np.ndarray, G: float = 1.0, eps: float = 0.0) -> np.ndarray:
    n = q.shape[0]
    a = np.zeros_like(q)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            r = q[j] - q[i]
            dist2 = float(np.dot(r, r)) + eps * eps
            a[i] += G * m[j] * r / (dist2 * math.sqrt(dist2))
    return a


def total_energy(q: np.ndarray, v: np.ndarray, m: np.ndarray, G: float = 1.0) -> float:
    ke = 0.5 * float(np.sum(m[:, None] * (v * v)))
    pe = 0.0
    n = q.shape[0]
    for i in range(n):
        for j in range(i + 1, n):
            pe -= G * m[i] * m[j] / float(np.linalg.norm(q[j] - q[i]))
    return ke + pe


def yoshida4_step(q: np.ndarray, v: np.ndarray, m: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be finite and positive")
    q = q.copy()
    v = v.copy()
    q += C_COEFFS[0] * dt * v
    for k in range(3):
        v += D_COEFFS[k] * dt * accel(q, m)
        q += C_COEFFS[k + 1] * dt * v
    return q, v


def simulate_yoshida(steps: int = 600, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    q, v, m = figure8_initial_state()
    energies = [total_energy(q, v, m)]
    traj = [q.copy()]
    for _ in range(steps):
        q, v = yoshida4_step(q, v, m, dt)
        traj.append(q.copy())
        energies.append(total_energy(q, v, m))
    return np.array(traj), np.array(energies)
