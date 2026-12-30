"""Planar 3-Body Gravitational Choreography (V2): 4th-Order Symplectic Yoshida vs RK4 + L_z diagnostics."""
from __future__ import annotations

import math
import numpy as np

CBRT2 = 2.0 ** (1.0 / 3.0)
W1 = 1.0 / (2.0 - CBRT2)
W0 = -CBRT2 / (2.0 - CBRT2)
C_COEFFS = (0.5 * W1, 0.5 * (W0 + W1), 0.5 * (W0 + W1), 0.5 * W1)
D_COEFFS = (W1, W0, W1)


def figure8_initial_state() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    q = np.array([[-0.97000436, 0.24308753], [0.97000436, -0.24308753], [0.0, 0.0]], dtype=np.float64)
    v3 = np.array([-0.93240737, -0.86473146], dtype=np.float64)
    v = np.array([-0.5 * v3, -0.5 * v3, v3], dtype=np.float64)
    return q, v, np.ones(3, dtype=np.float64)


def accel(q: np.ndarray, m: np.ndarray, G: float = 1.0, eps: float = 0.0) -> np.ndarray:
    n = q.shape[0]
    a = np.zeros_like(q)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            r = q[j] - q[i]
            dist2 = float(np.dot(r, r)) + eps * eps
            if dist2 <= 0.0:
                raise ValueError("Coinciding bodies with zero softening")
            a[i] += G * m[j] * r / (dist2 * math.sqrt(dist2))
    return a


def total_energy(q: np.ndarray, v: np.ndarray, m: np.ndarray, G: float = 1.0) -> float:
    ke = 0.5 * float(np.sum(m[:, None] * (v * v)))
    pe = 0.0
    for i in range(q.shape[0]):
        for j in range(i + 1, q.shape[0]):
            d = float(np.linalg.norm(q[j] - q[i]))
            if d <= 0.0:
                raise ValueError("Zero separation in potential energy")
            pe -= G * m[i] * m[j] / d
    return ke + pe


def total_angular_momentum(q: np.ndarray, v: np.ndarray, m: np.ndarray) -> float:
    return float(np.sum(m * (q[:, 0] * v[:, 1] - q[:, 1] * v[:, 0])))


def yoshida4_step(q: np.ndarray, v: np.ndarray, m: np.ndarray, dt: float, G: float = 1.0, eps: float = 0.0):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be finite and positive")
    q, v = q.copy(), v.copy()
    q += C_COEFFS[0] * dt * v
    for k in range(3):
        v += D_COEFFS[k] * dt * accel(q, m, G=G, eps=eps)
        q += C_COEFFS[k + 1] * dt * v
    return q, v


def rk4_step(q: np.ndarray, v: np.ndarray, m: np.ndarray, dt: float, G: float = 1.0, eps: float = 0.0):
    k1q, k1v = v, accel(q, m, G=G, eps=eps)
    k2q, k2v = v + 0.5 * dt * k1v, accel(q + 0.5 * dt * k1q, m, G=G, eps=eps)
    k3q, k3v = v + 0.5 * dt * k2v, accel(q + 0.5 * dt * k2q, m, G=G, eps=eps)
    k4q, k4v = v + dt * k3v, accel(q + dt * k3q, m, G=G, eps=eps)
    return q + (dt / 6.0) * (k1q + 2 * k2q + 2 * k3q + k4q), v + (dt / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v)


def simulate_yoshida(steps: int = 600, dt: float = 0.01):
    if steps < 0:
        raise ValueError("steps must be >= 0")
    q, v, m = figure8_initial_state()
    energies = [total_energy(q, v, m)]
    ang_mom = [total_angular_momentum(q, v, m)]
    traj = [q.copy()]
    for _ in range(steps):
        q, v = yoshida4_step(q, v, m, dt)
        traj.append(q.copy())
        energies.append(total_energy(q, v, m))
        ang_mom.append(total_angular_momentum(q, v, m))
    return np.array(traj), np.array(energies), np.array(ang_mom)
