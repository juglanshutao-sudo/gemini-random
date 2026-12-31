"""FitzHugh-Nagumo excitable neuron ODE integrator, equilibrium & Hopf bifurcation analyzer (V2)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np


@dataclass
class FHNParams:
    a: float = 0.7
    b: float = 0.8
    eps: float = 0.08
    i_ext: float = 0.5


def rhs(v: float, w: float, p: FHNParams, i_pulse: float = 0.0) -> Tuple[float, float]:
    return (v - (v ** 3) / 3.0 - w + p.i_ext + i_pulse, p.eps * (v + p.a - p.b * w))


def rk4_integrate(
    v0: float, w0: float, p: FHNParams, dt: float = 0.05, steps: int = 2000,
    pulse_window: Tuple[float, float, float] | None = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if dt <= 0 or steps < 1:
        raise ValueError("dt must be > 0 and steps >= 1")
    t = np.arange(steps + 1, dtype=np.float64) * dt
    vs = np.empty(steps + 1, dtype=np.float64)
    ws = np.empty(steps + 1, dtype=np.float64)
    v, w = float(v0), float(w0)
    vs[0], ws[0] = v, w
    for k in range(steps):
        tk = t[k]
        ip = 0.0
        if pulse_window is not None and pulse_window[0] <= tk <= pulse_window[1]:
            ip = pulse_window[2]
        k1v, k1w = rhs(v, w, p, ip)
        k2v, k2w = rhs(v + 0.5 * dt * k1v, w + 0.5 * dt * k1w, p, ip)
        k3v, k3w = rhs(v + 0.5 * dt * k2v, w + 0.5 * dt * k2w, p, ip)
        k4v, k4w = rhs(v + dt * k3v, w + dt * k3w, p, ip)
        v += (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
        w += (dt / 6.0) * (k1w + 2.0 * k2w + 2.0 * k3w + k4w)
        if not (np.isfinite(v) and np.isfinite(w)) or abs(v) > 1e6:
            raise FloatingPointError("Integration diverged; reduce dt")
        vs[k + 1], ws[k + 1] = v, w
    return t, vs, ws


def find_equilibria(p: FHNParams, tol: float = 1e-9) -> List[dict]:
    if abs(p.b) < 1e-12:
        roots = np.array([-p.a])
    else:
        coeffs = [-1.0 / 3.0, 0.0, 1.0 - 1.0 / p.b, p.i_ext - p.a / p.b]
        raw = np.roots(coeffs)
        roots = np.sort(np.real(raw[np.abs(np.imag(raw)) < 1e-7]))
    out = []
    for v_star in roots:
        w_star = (v_star + p.a) / p.b if abs(p.b) > 1e-12 else (v_star - v_star ** 3 / 3.0 + p.i_ext)
        tr = (1.0 - v_star * v_star) - p.eps * p.b
        det = p.eps * (1.0 - p.b * (1.0 - v_star * v_star))
        disc = tr * tr - 4.0 * det
        if abs(det) <= tol:
            kind = "degenerate_saddle_node"
        elif det < 0:
            kind = "saddle"
        elif abs(tr) <= tol:
            kind = "hopf_center"
        elif tr < 0:
            kind = "stable_focus" if disc < 0 else "stable_node"
        else:
            kind = "unstable_focus" if disc < 0 else "unstable_node"
        out.append({"v": float(v_star), "w": float(w_star), "trace": float(tr), "det": float(det), "kind": kind})
    return out


def count_spikes(vs: np.ndarray, v_high: float = 0.5, v_low: float = 0.0) -> int:
    """Hysteresis spike counter: requires crossing below v_low before counting next upward crossing of v_high."""
    armed = True
    spikes = 0
    for val in vs:
        if armed and val >= v_high:
            spikes += 1
            armed = False
        elif not armed and val <= v_low:
            armed = True
    return spikes
