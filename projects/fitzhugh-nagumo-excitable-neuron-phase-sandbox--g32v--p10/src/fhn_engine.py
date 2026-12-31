"""FitzHugh-Nagumo excitable neuron ODE integrator, equilibrium & Hopf bifurcation analyzer.

dv/dt = v - v^3 / 3 - w + I_ext
dw/dt = eps * (v + a - b * w)
"""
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


def rhs(v: float, w: float, p: FHNParams) -> Tuple[float, float]:
    return (v - (v ** 3) / 3.0 - w + p.i_ext, p.eps * (v + p.a - p.b * w))


def rk4_integrate(v0: float, w0: float, p: FHNParams, dt: float = 0.05, steps: int = 2000) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    t = np.arange(steps + 1, dtype=np.float64) * dt
    vs = np.empty(steps + 1, dtype=np.float64)
    ws = np.empty(steps + 1, dtype=np.float64)
    v, w = float(v0), float(w0)
    vs[0], ws[0] = v, w
    for k in range(steps):
        k1v, k1w = rhs(v, w, p)
        k2v, k2w = rhs(v + 0.5 * dt * k1v, w + 0.5 * dt * k1w, p)
        k3v, k3w = rhs(v + 0.5 * dt * k2v, w + 0.5 * dt * k2w, p)
        k4v, k4w = rhs(v + dt * k3v, w + dt * k3w, p)
        v += (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
        w += (dt / 6.0) * (k1w + 2.0 * k2w + 2.0 * k3w + k4w)
        vs[k + 1], ws[k + 1] = v, w
    return t, vs, ws


def find_equilibria(p: FHNParams) -> List[dict]:
    """Solve v - v^3/3 - (v + a)/b + I_ext = 0 for real roots and classify Jacobian stability."""
    if abs(p.b) < 1e-12:
        roots = np.array([-p.a])
    else:
        # -1/3 v^3 + (1 - 1/b) v + (I_ext - a/b) = 0
        coeffs = [-1.0 / 3.0, 0.0, 1.0 - 1.0 / p.b, p.i_ext - p.a / p.b]
        raw = np.roots(coeffs)
        roots = np.sort(np.real(raw[np.abs(np.imag(raw)) < 1e-7]))
    out = []
    for v_star in roots:
        w_star = (v_star + p.a) / p.b if abs(p.b) > 1e-12 else (v_star - v_star ** 3 / 3.0 + p.i_ext)
        tr = (1.0 - v_star * v_star) - p.eps * p.b
        det = p.eps * (1.0 - p.b * (1.0 - v_star * v_star))
        disc = tr * tr - 4.0 * det
        if det < 0:
            kind = "saddle"
        elif tr < 0:
            kind = "stable_focus" if disc < 0 else "stable_node"
        else:
            kind = "unstable_focus" if disc < 0 else "unstable_node"
        out.append({"v": float(v_star), "w": float(w_star), "trace": float(tr), "det": float(det), "kind": kind})
    return out


def count_spikes(vs: np.ndarray, threshold: float = 0.5) -> int:
    above = vs > threshold
    return int(np.sum((~above[:-1]) & above[1:]))
