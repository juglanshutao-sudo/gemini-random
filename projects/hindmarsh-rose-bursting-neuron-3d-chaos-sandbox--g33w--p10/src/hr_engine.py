"""Hindmarsh-Rose (1984) 3D bursting neuron RK4 ODE engine & ISI burst analyzer."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class HRParams:
    a: float = 1.0
    b: float = 3.0
    c: float = 1.0
    d: float = 5.0
    r: float = 0.006
    s: float = 4.0
    x_rest: float = -1.6
    I_ext: float = 3.25


def hr_rhs(state: Tuple[float, float, float], p: HRParams) -> Tuple[float, float, float]:
    x, y, z = state
    dx = y - p.a * x**3 + p.b * x**2 - z + p.I_ext
    dy = p.c - p.d * x**2 - y
    dz = p.r * (p.s * (x - p.x_rest) - z)
    return dx, dy, dz


def integrate_hr(
    p: HRParams,
    y0: Tuple[float, float, float] = (-1.3, -7.5, 2.5),
    dt: float = 0.02,
    steps: int = 12000,
) -> Tuple[List[float], List[Tuple[float, float, float]]]:
    if dt <= 0 or steps < 1:
        raise ValueError("dt must be > 0 and steps >= 1")
    ts = [0.0]
    traj = [y0]
    x, y, z = y0
    for i in range(1, steps + 1):
        k1 = hr_rhs((x, y, z), p)
        k2 = hr_rhs((x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2]), p)
        k3 = hr_rhs((x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2]), p)
        k4 = hr_rhs((x + dt * k3[0], y + dt * k3[1], z + dt * k3[2]), p)
        x += (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        y += (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        z += (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        ts.append(i * dt)
        traj.append((x, y, z))
    return ts, traj


def detect_spikes_and_isi(ts: List[float], traj: List[Tuple[float, float, float]], thresh_hi: float = 0.2, thresh_lo: float = -0.3) -> Tuple[List[float], List[float]]:
    spike_times: List[float] = []
    armed = True
    for t, (x, _, _) in zip(ts, traj):
        if armed and x >= thresh_hi:
            spike_times.append(t)
            armed = False
        elif not armed and x <= thresh_lo:
            armed = True
    isis = [spike_times[i + 1] - spike_times[i] for i in range(len(spike_times) - 1)]
    return spike_times, isis
