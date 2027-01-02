"""Analytical Series & Parallel RLC Frequency Response, Bode, Nyquist, and Step Response Engine (V2)."""
import math
from typing import Dict, List, Tuple

EPS = 1e-6


def rlc_metrics(R: float, L: float, C: float, topology: str = "series_lowpass") -> Dict[str, float]:
    if R <= 0 or L <= 0 or C <= 0:
        raise ValueError("R, L, C must be strictly positive")
    w0 = 1.0 / math.sqrt(L * C)
    f0 = w0 / (2.0 * math.pi)
    Q = R * math.sqrt(C / L) if topology.startswith("parallel") else (1.0 / R) * math.sqrt(L / C)
    zeta = 1.0 / (2.0 * Q)
    bw_hz = f0 / Q
    regime = "underdamped" if zeta < 1.0 - EPS else ("critically_damped" if zeta <= 1.0 + EPS else "overdamped")
    return {"w0_rad_s": w0, "f0_hz": f0, "Q": Q, "zeta": zeta, "bandwidth_hz": bw_hz, "damping_regime": regime}


def transfer_function(R: float, L: float, C: float, freq_hz: float, topology: str = "series_lowpass") -> complex:
    if R <= 0 or L <= 0 or C <= 0 or freq_hz < 0:
        raise ValueError("R, L, C must be > 0 and freq_hz >= 0")
    w = 2.0 * math.pi * freq_hz
    s = 1j * w
    if topology == "series_lowpass":
        return 1.0 / (L * C * s * s + R * C * s + 1.0)
    if topology == "series_bandpass":
        return (R * C * s) / (L * C * s * s + R * C * s + 1.0)
    if topology == "series_highpass":
        return (L * C * s * s) / (L * C * s * s + R * C * s + 1.0)
    if topology == "parallel_bandpass":
        return (s / (R * C)) / (s * s + s / (R * C) + 1.0 / (L * C))
    raise ValueError(f"Unknown topology: {topology}")


def bode_nyquist_sweep(R: float, L: float, C: float, topology: str = "series_lowpass", n_pts: int = 200) -> List[Dict[str, float]]:
    m = rlc_metrics(R, L, C, topology)
    f0 = m["f0_hz"]
    f_min, f_max = f0 / 30.0, f0 * 30.0
    out = []
    for i in range(n_pts):
        f = f_min * ((f_max / f_min) ** (i / max(n_pts - 1, 1)))
        H = transfer_function(R, L, C, f, topology)
        mag = abs(H)
        out.append({"freq_hz": f, "mag": mag, "mag_db": 20.0 * math.log10(max(mag, 1e-12)), "phase_deg": math.degrees(math.atan2(H.imag, H.real)), "re": H.real, "im": H.imag})
    return out


def step_response_lowpass(R: float, L: float, C: float, n_pts: int = 160) -> List[Tuple[float, float]]:
    m = rlc_metrics(R, L, C, "series_lowpass")
    w0, zeta = m["w0_rad_s"], m["zeta"]
    if zeta > 1.0 + EPS:
        rad = math.sqrt(max(zeta * zeta - 1.0, 0.0))
        slow_pole = w0 * (zeta - rad)
        t_end = 8.0 / max(slow_pole, 1e-12)
    else:
        t_end = 10.0 / (w0 * max(zeta, 0.05))
    pts = []
    for i in range(n_pts):
        t = t_end * i / max(n_pts - 1, 1)
        if zeta < 1.0 - EPS:
            wd = w0 * math.sqrt(1.0 - zeta * zeta)
            phi = math.acos(zeta)
            y = 1.0 - (math.exp(-zeta * w0 * t) / math.sqrt(1.0 - zeta * zeta)) * math.sin(wd * t + phi)
        elif zeta <= 1.0 + EPS:
            y = 1.0 - math.exp(-w0 * t) * (1.0 + w0 * t)
        else:
            rad = math.sqrt(max(zeta * zeta - 1.0, 0.0))
            s1 = -w0 * (zeta - rad)
            s2 = -w0 * (zeta + rad)
            y = 1.0 + (s2 * math.exp(s1 * t) - s1 * math.exp(s2 * t)) / (s1 - s2)
        pts.append((t, y))
    return pts
