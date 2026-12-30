"""2D Acoustic Doppler Shift & Supersonic Mach Cone Wavefront Engine (V2 with strict validation)."""
from __future__ import annotations
import math
from typing import Dict, List, Optional, Tuple


def mach_number(v_source: float, c_sound: float = 343.0) -> float:
    if c_sound <= 0.0:
        raise ValueError("c_sound must be positive.")
    return abs(v_source) / c_sound


def mach_cone_half_angle_deg(v_source: float, c_sound: float = 343.0) -> Optional[float]:
    m = mach_number(v_source, c_sound)
    if m <= 1.0:
        return None
    return math.degrees(math.asin(1.0 / m))


def doppler_observed_frequency(
    f_emit: float,
    src_pos: Tuple[float, float],
    src_vel: Tuple[float, float],
    obs_pos: Tuple[float, float],
    obs_vel: Tuple[float, float] = (0.0, 0.0),
    c_sound: float = 343.0,
) -> Optional[float]:
    if c_sound <= 0.0:
        raise ValueError("c_sound must be positive.")
    if f_emit < 0.0:
        raise ValueError("f_emit must be non-negative.")
    dx = obs_pos[0] - src_pos[0]
    dy = obs_pos[1] - src_pos[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-12:
        return f_emit
    ux, uy = dx / dist, dy / dist
    v_s_radial = src_vel[0] * ux + src_vel[1] * uy
    v_o_radial = -(obs_vel[0] * ux + obs_vel[1] * uy)
    denom = c_sound - v_s_radial
    if denom <= 1e-9:
        return None
    return f_emit * (c_sound + v_o_radial) / denom


def simulate_wavefronts(
    v_source: float,
    c_sound: float = 343.0,
    emit_rate: float = 5.0,
    t_total: float = 2.0,
) -> List[Dict[str, float]]:
    if c_sound <= 0.0:
        raise ValueError("c_sound must be positive.")
    if emit_rate <= 0.0:
        raise ValueError("emit_rate must be positive.")
    if t_total < 0.0:
        raise ValueError("t_total must be non-negative.")
    dt_emit = 1.0 / emit_rate
    waves = []
    k = 0
    while k * dt_emit <= t_total + 1e-9:
        t_emit = k * dt_emit
        radius = c_sound * (t_total - t_emit)
        waves.append({"t_emit": round(t_emit, 6), "cx": round(v_source * t_emit, 6), "cy": 0.0, "radius": round(radius, 6)})
        k += 1
    return waves
