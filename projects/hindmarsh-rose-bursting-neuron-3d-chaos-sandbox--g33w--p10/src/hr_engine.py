from dataclasses import dataclass
from typing import Dict, List, Tuple
import math


@dataclass
class HRParams:
    a: float = 1.0
    b: float = 3.0
    c: float = 1.0
    d: float = 5.0
    r: float = 0.006
    s: float = 4.0
    x_r: float = -1.6
    I_ext: float = 3.25


def hr_rhs(x: float, y: float, z: float, p: HRParams) -> Tuple[float, float, float]:
    dx = y - p.a * (x ** 3) + p.b * (x ** 2) - z + p.I_ext
    dy = p.c - p.d * (x ** 2) - y
    dz = p.r * (p.s * (x - p.x_r) - z)
    return dx, dy, dz


def integrate_hr(
    p: HRParams,
    dt: float = 0.02,
    steps: int = 4000,
    x0: float = -1.2,
    y0: float = -6.0,
    z0: float = 2.0,
    max_abs: float = 1e4,
) -> List[Tuple[float, float, float]]:
    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError("dt must be finite and > 0.")
    if steps < 1:
        raise ValueError("steps must be >= 1.")
    x, y, z = float(x0), float(y0), float(z0)
    traj = [(x, y, z)]
    for _ in range(steps):
        try:
            k1 = hr_rhs(x, y, z, p)
            k2 = hr_rhs(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], p)
            k3 = hr_rhs(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], p)
            k4 = hr_rhs(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], p)
            xn = x + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            yn = y + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            zn = z + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        except OverflowError as exc:
            raise ValueError("Hindmarsh-Rose integration diverged (OverflowError); reduce dt or I_ext.") from exc
        if not (math.isfinite(xn) and math.isfinite(yn) and math.isfinite(zn)) or max(abs(xn), abs(yn), abs(zn)) > max_abs:
            raise ValueError("Hindmarsh-Rose integration diverged (state exceeded finite bound); reduce dt or I_ext.")
        x, y, z = xn, yn, zn
        traj.append((x, y, z))
    return traj


def extract_spike_metrics(
    traj: List[Tuple[float, float, float]], dt: float = 0.02, thresh_hi: float = 0.5, thresh_lo: float = -0.2
) -> Dict[str, float]:
    if thresh_hi <= thresh_lo:
        raise ValueError("Hysteresis requires thresh_hi > thresh_lo.")
    spikes = []
    armed = True
    for i, (x, _, _) in enumerate(traj):
        if armed and x >= thresh_hi:
            spikes.append(i * dt)
            armed = False
        elif not armed and x <= thresh_lo:
            armed = True
    isis = [spikes[i + 1] - spikes[i] for i in range(len(spikes) - 1)]
    mean_isi = sum(isis) / len(isis) if isis else 0.0
    cv = (math.sqrt(sum((v - mean_isi) ** 2 for v in isis) / len(isis)) / mean_isi) if (len(isis) > 1 and mean_isi > 0) else 0.0
    return {"spike_count": len(spikes), "mean_isi": round(mean_isi, 4), "isi_cv": round(cv, 4)}
