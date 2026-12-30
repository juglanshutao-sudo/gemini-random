"""2D Acoustics Doppler Shift & Supersonic Mach Cone Wavefront Simulator."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple
import math


@dataclass
class Wavefront:
    x0: float
    y0: float
    t_emit: float


def mach_number(v_source: float, c_sound: float = 343.0) -> float:
    if c_sound <= 0.0:
        raise ValueError("c_sound must be positive.")
    return abs(v_source) / c_sound


def mach_cone_half_angle_deg(v_source: float, c_sound: float = 343.0) -> Optional[float]:
    """Return Mach cone half-angle arcsin(1/M) in degrees for supersonic M > 1, else None."""
    m = mach_number(v_source, c_sound)
    if m <= 1.0:
        return None
    return math.degrees(math.asin(1.0 / m))


def doppler_observed_frequency(
    f_emit: float, c_sound: float,
    src_pos: Tuple[float, float], src_vel: Tuple[float, float],
    obs_pos: Tuple[float, float], obs_vel: Tuple[float, float] = (0.0, 0.0),
) -> Optional[float]:
    """2D relativistic-free acoustic Doppler frequency observed along line-of-sight."""
    dx = obs_pos[0] - src_pos[0]
    dy = obs_pos[1] - src_pos[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-12:
        return f_emit
    ux, uy = dx / dist, dy / dist
    # Radial velocity components along source -> observer unit vector
    v_s_rad = src_vel[0] * ux + src_vel[1] * uy
    v_o_rad = obs_vel[0] * ux + obs_vel[1] * uy
    denom = c_sound - v_s_rad
    if denom <= 1e-9:
        return None  # Shock / supersonic singularity ahead of source
    return f_emit * (c_sound - v_o_rad) / denom


def simulate_wavefronts(v_source: float, c_sound: float, emit_rate: float, t_total: float) -> List[Tuple[float, float, float]]:
    """Return list of (center_x, center_y, radius) for circular wavefronts emitted along +x up to t_total."""
    dt = 1.0 / emit_rate
    n = int(t_total / dt)
    waves = []
    for k in range(n + 1):
        te = k * dt
        r = c_sound * (t_total - te)
        waves.append((v_source * te, 0.0, r))
    return waves
