"""Long-Horizon Hamiltonian Kepler Integrators (V2): Euler, RK4, Velocity Verlet, Yoshida4."""
from __future__ import annotations
import math
from typing import Dict, Tuple
import numpy as np


def kepler_accel(q: np.ndarray, mu: float = 1.0) -> np.ndarray:
    r2 = float(q[0] * q[0] + q[1] * q[1])
    r = math.sqrt(r2)
    return -mu * q / (r2 * r)


def invariants(q: np.ndarray, p: np.ndarray, mu: float = 1.0) -> Tuple[float, float, np.ndarray]:
    r = math.hypot(q[0], q[1])
    energy = 0.5 * (p[0] * p[0] + p[1] * p[1]) - mu / r
    ang_mom = q[0] * p[1] - q[1] * p[0]
    e_vec = np.array([p[1] * ang_mom / mu - q[0] / r, -p[0] * ang_mom / mu - q[1] / r], dtype=np.float64)
    return energy, ang_mom, e_vec


def initial_state(ecc: float, a: float = 1.0, mu: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
    q0 = np.array([a * (1.0 - ecc), 0.0], dtype=np.float64)
    p0 = np.array([0.0, math.sqrt(mu * (1.0 + ecc) / (a * (1.0 - ecc)))], dtype=np.float64)
    return q0, p0


def step_euler(q: np.ndarray, p: np.ndarray, h: float, mu: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
    a = kepler_accel(q, mu)
    return q + h * p, p + h * a


def step_rk4(q: np.ndarray, p: np.ndarray, h: float, mu: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
    k1q, k1p = p, kepler_accel(q, mu)
    k2q, k2p = p + 0.5 * h * k1p, kepler_accel(q + 0.5 * h * k1q, mu)
    k3q, k3p = p + 0.5 * h * k2p, kepler_accel(q + 0.5 * h * k2q, mu)
    k4q, k4p = p + h * k3p, kepler_accel(q + h * k3q, mu)
    q_new = q + (h / 6.0) * (k1q + 2.0 * k2q + 2.0 * k3q + k4q)
    p_new = p + (h / 6.0) * (k1p + 2.0 * k2p + 2.0 * k3p + k4p)
    return q_new, p_new


def step_verlet(q: np.ndarray, p: np.ndarray, h: float, a_curr: np.ndarray, mu: float = 1.0):
    p_half = p + 0.5 * h * a_curr
    q_new = q + h * p_half
    a_new = kepler_accel(q_new, mu)
    p_new = p_half + 0.5 * h * a_new
    return q_new, p_new, a_new


_CBRT2 = 2.0 ** (1.0 / 3.0)
_W1 = 1.0 / (2.0 - _CBRT2)
_W0 = -_CBRT2 / (2.0 - _CBRT2)
_C = (_W1 / 2.0, (_W0 + _W1) / 2.0, (_W0 + _W1) / 2.0, _W1 / 2.0)
_D = (_W1, _W0, _W1)


def step_yoshida4(q: np.ndarray, p: np.ndarray, h: float, mu: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
    q = q + _C[0] * h * p
    p = p + _D[0] * h * kepler_accel(q, mu)
    q = q + _C[1] * h * p
    p = p + _D[1] * h * kepler_accel(q, mu)
    q = q + _C[2] * h * p
    p = p + _D[2] * h * kepler_accel(q, mu)
    q = q + _C[3] * h * p
    return q, p


EVALS_PER_STEP = {"Euler": 1, "RK4": 4, "VelocityVerlet": 1, "Yoshida4": 3}


def integrate_orbit(method: str, ecc: float, orbits: int, evals_per_orbit: int = 240, a: float = 1.0, mu: float = 1.0) -> Dict:
    period = 2.0 * math.pi * math.sqrt((a ** 3) / mu)
    steps_per_orbit = max(12, evals_per_orbit // EVALS_PER_STEP[method])
    h = period / steps_per_orbit
    total_steps = steps_per_orbit * orbits

    q, p = initial_state(ecc, a=a, mu=mu)
    e0, l0, evec0 = invariants(q, p, mu)
    a_curr = kepler_accel(q, mu) if method == "VelocityVerlet" else None

    sample_stride = max(1, total_steps // 600)
    t_hist, rel_e_hist, rel_l_hist, prec_hist = [0.0], [0.0], [0.0], [0.0]
    prev_theta = math.atan2(evec0[1], evec0[0])
    cum_prec = 0.0
    traj = [q.copy()]
    max_rel_e = 0.0
    max_rel_l = 0.0
    exploded = False
    escaped = False

    for step in range(1, total_steps + 1):
        if method == "Euler":
            q, p = step_euler(q, p, h, mu)
        elif method == "RK4":
            q, p = step_rk4(q, p, h, mu)
        elif method == "VelocityVerlet":
            q, p, a_curr = step_verlet(q, p, h, a_curr, mu)
        elif method == "Yoshida4":
            q, p = step_yoshida4(q, p, h, mu)
        else:
            raise ValueError(f"Unknown method: {method}")

        if not (np.all(np.isfinite(q)) and np.all(np.isfinite(p))) or np.linalg.norm(q) > 1e4:
            exploded = True
            escaped = True
            break

        e, l_val, evec = invariants(q, p, mu)
        if e >= 0.0:
            escaped = True
        rel_e = abs((e - e0) / e0)
        rel_l = abs((l_val - l0) / l0) if abs(l0) > 1e-12 else 0.0
        max_rel_e = max(max_rel_e, rel_e)
        max_rel_l = max(max_rel_l, rel_l)

        # Track unwrapped signed precession continuously
        if np.linalg.norm(evec) > 1e-10:
            theta = math.atan2(evec[1], evec[0])
            d_theta = (theta - prev_theta + math.pi) % (2.0 * math.pi) - math.pi
            cum_prec += d_theta
            prev_theta = theta

        if step % sample_stride == 0 or step == total_steps:
            t_hist.append(step * h / period)
            rel_e_hist.append(rel_e)
            rel_l_hist.append(rel_l)
            prec_hist.append(cum_prec)
            if step <= steps_per_orbit * 5:
                traj.append(q.copy())

    return {
        "method": method, "ecc": ecc, "orbits": orbits,
        "evals_per_orbit": steps_per_orbit * EVALS_PER_STEP[method],
        "steps_per_orbit": steps_per_orbit, "h": h,
        "exploded": exploded, "escaped": escaped,
        "max_rel_energy_err": max_rel_e,
        "final_rel_energy_err": rel_e_hist[-1],
        "max_rel_angmom_err": max_rel_l,
        "final_precession_rad": prec_hist[-1],
        "t_orbits": t_hist, "rel_e_hist": rel_e_hist, "prec_hist": prec_hist,
        "traj": np.array(traj),
    }
