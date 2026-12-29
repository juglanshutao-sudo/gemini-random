#!/usr/bin/env python3
"""Hamiltonian integrators & benchmark suite:
- Separable Hénon-Heiles system (H = 0.5*(px^2+py^2) + 0.5*(x^2+y^2) + x^2*y - y^3/3)
- Non-separable Double Pendulum (testing the explicit-splitting symplecticity trap vs Implicit Midpoint & RK4)
"""
from __future__ import annotations
import math, json, argparse, pathlib
import numpy as np

# Yoshida 4th-order coefficients (1990)
_CBRT2 = 2.0 ** (1.0 / 3.0)
_W1 = 1.0 / (2.0 - _CBRT2)
_W0 = -_CBRT2 / (2.0 - _CBRT2)
YOSHIDA_C = [_W1 / 2.0, (_W0 + _W1) / 2.0, (_W0 + _W1) / 2.0, _W1 / 2.0]
YOSHIDA_D = [_W1, _W0, _W1, 0.0]


# ---------- System 1: Hénon-Heiles (Separable) ----------
def hh_energy(state: np.ndarray) -> float:
    x, y, px, py = state
    return 0.5 * (px * px + py * py) + 0.5 * (x * x + y * y) + (x * x * y - (y ** 3) / 3.0)

def hh_force(q: np.ndarray) -> np.ndarray:
    x, y = q[0], q[1]
    fx = -(x + 2.0 * x * y)
    fy = -(y + x * x - y * y)
    return np.array([fx, fy], dtype=np.float64)

def hh_rhs(state: np.ndarray) -> np.ndarray:
    x, y, px, py = state
    f = hh_force(np.array([x, y]))
    return np.array([px, py, f[0], f[1]], dtype=np.float64)


def step_euler_hh(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    return s + dt * hh_rhs(s), 1

def step_rk4_hh(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    k1 = hh_rhs(s)
    k2 = hh_rhs(s + 0.5 * dt * k1)
    k3 = hh_rhs(s + 0.5 * dt * k2)
    k4 = hh_rhs(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4), 4

def step_verlet_hh(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    q = s[:2].copy()
    p = s[2:].copy()
    p += 0.5 * dt * hh_force(q)
    q += dt * p
    p += 0.5 * dt * hh_force(q)
    return np.concatenate([q, p]), 2

def step_yoshida4_hh(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    q = s[:2].copy()
    p = s[2:].copy()
    nfe = 0
    for c, d in zip(YOSHIDA_C, YOSHIDA_D):
        q += c * dt * p
        if d != 0.0:
            p += d * dt * hh_force(q)
            nfe += 1
    return np.concatenate([q, p]), nfe


# ---------- System 2: Double Pendulum (Non-Separable Hamiltonian) ----------
def dp_energy(state: np.ndarray, g: float = 9.81) -> float:
    th1, th2, p1, p2 = state
    d = th1 - th2
    cd = math.cos(d)
    sd = math.sin(d)
    denom = 1.0 + sd * sd  # m1=m2=l1=l2=1 -> det(M) = 2 - cos^2(d) = 1 + sin^2(d)
    T = (p1 * p1 + 2.0 * p2 * p2 - 2.0 * p1 * p2 * cd) / (2.0 * denom)
    V = -g * (2.0 * math.cos(th1) + math.cos(th2))
    return T + V

def dp_rhs(state: np.ndarray, g: float = 9.81) -> np.ndarray:
    th1, th2, p1, p2 = state
    d = th1 - th2
    cd = math.cos(d)
    sd = math.sin(d)
    denom = 1.0 + sd * sd
    dth1 = (p1 - p2 * cd) / denom
    dth2 = (2.0 * p2 - p1 * cd) / denom
    h1 = (p1 * p2 * sd) / denom
    h2 = ((p1 * p1 + 2.0 * p2 * p2 - 2.0 * p1 * p2 * cd) * sd * cd) / (denom * denom)
    dp1 = -2.0 * g * math.sin(th1) - h1 + h2
    dp2 = -g * math.sin(th2) + h1 - h2
    return np.array([dth1, dth2, dp1, dp2], dtype=np.float64)

def step_rk4_dp(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    k1 = dp_rhs(s)
    k2 = dp_rhs(s + 0.5 * dt * k1)
    k3 = dp_rhs(s + 0.5 * dt * k2)
    k4 = dp_rhs(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4), 4

def step_naive_split_dp(s: np.ndarray, dt: float) -> tuple[np.ndarray, int]:
    """Deliberate counterexample: naive kick-drift on non-separable H breaks symplecticity."""
    rhs1 = dp_rhs(s)
    p_half = s[2:] + 0.5 * dt * rhs1[2:]
    s_mid = np.concatenate([s[:2], p_half])
    rhs2 = dp_rhs(s_mid)
    q_new = s[:2] + dt * rhs2[:2]
    s_end = np.concatenate([q_new, p_half])
    rhs3 = dp_rhs(s_end)
    p_new = p_half + 0.5 * dt * rhs3[2:]
    return np.concatenate([q_new, p_new]), 3

def step_implicit_midpoint_dp(s: np.ndarray, dt: float, tol: float = 1e-12, max_iter: int = 12) -> tuple[np.ndarray, int]:
    """Gauss-Legendre 2nd-order implicit midpoint — genuinely symplectic for non-separable H."""
    y = s + dt * dp_rhs(s)
    nfe = 1
    for _ in range(max_iter):
        mid = 0.5 * (s + y)
        y_next = s + dt * dp_rhs(mid)
        nfe += 1
        if np.max(np.abs(y_next - y)) < tol:
            return y_next, nfe
        y = y_next
    return y, nfe


def run_trajectory(step_fn, energy_fn, s0: np.ndarray, dt: float, T: float, record_poincare: bool = False):
    steps = int(round(T / dt))
    s = s0.astype(np.float64).copy()
    e0 = energy_fn(s)
    max_rel_err = 0.0
    total_nfe = 0
    sample_stride = max(1, steps // 400)
    times, rel_errs = [0.0], [0.0]
    poincare = []
    diverged = False

    for i in range(1, steps + 1):
        s_prev = s
        s, nfe = step_fn(s, dt)
        total_nfe += nfe
        if not np.all(np.isfinite(s)) or np.max(np.abs(s)) > 1e4:
            diverged = True
            max_rel_err = float("inf")
            break
        e = energy_fn(s)
        denom = max(abs(e0), 1e-12)
        rel = abs(e - e0) / denom
        if rel > max_rel_err:
            max_rel_err = rel
        if i % sample_stride == 0:
            times.append(i * dt)
            rel_errs.append(rel)
        if record_poincare and s_prev[0] <= 0.0 < s[0] and s[2] > 0.0:
            # Linear interpolation of x=0 crossing
            alpha = -s_prev[0] / (s[0] - s_prev[0] + 1e-15)
            y_c = s_prev[1] + alpha * (s[1] - s_prev[1])
            py_c = s_prev[3] + alpha * (s[3] - s_prev[3])
            poincare.append([round(float(y_c), 5), round(float(py_c), 5)])

    return {
        "dt": dt,
        "T": T,
        "steps": steps,
        "total_nfe": total_nfe,
        "e0": float(e0),
        "max_rel_energy_err": float(max_rel_err),
        "final_rel_energy_err": float(rel_errs[-1]) if not diverged else float("inf"),
        "diverged": diverged,
        "times": times,
        "rel_errs": rel_errs,
        "poincare": poincare[:500],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/benchmark_results.json")
    parser.add_argument("--horizon", type=float, default=500.0)
    args = parser.parse_args()

    # Hénon-Heiles initial condition at E = 1/12 (mixed regular/chaotic regime)
    y0, py0, x0 = 0.1, 0.0, 0.0
    E_target = 1.0 / 12.0
    px0 = math.sqrt(2.0 * (E_target - 0.5 * y0 * y0 + (y0 ** 3) / 3.0))
    hh_s0 = np.array([x0, y0, px0, py0], dtype=np.float64)

    hh_methods = {
        "euler": step_euler_hh,
        "rk4": step_rk4_hh,
        "verlet": step_verlet_hh,
        "yoshida4": step_yoshida4_hh,
    }
    hh_dts = [0.02, 0.05, 0.1, 0.2]
    hh_results = {}
    for name, fn in hh_methods.items():
        hh_results[name] = []
        for dt in hh_dts:
            res = run_trajectory(fn, hh_energy, hh_s0, dt, args.horizon, record_poincare=(dt == 0.1))
            hh_results[name].append(res)

    # Non-separable Double Pendulum test (T=100, chaotic IC)
    dp_s0 = np.array([1.2, -0.6, 0.0, 0.0], dtype=np.float64)
    dp_methods = {
        "rk4": step_rk4_dp,
        "naive_split": step_naive_split_dp,
        "implicit_midpoint": step_implicit_midpoint_dp,
    }
    dp_dts = [0.005, 0.01, 0.02]
    dp_results = {}
    for name, fn in dp_methods.items():
        dp_results[name] = [run_trajectory(fn, dp_energy, dp_s0, dt, 100.0) for dt in dp_dts]

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "henon_heiles": {"e0": float(hh_energy(hh_s0)), "horizon": args.horizon, "results": hh_results},
        "double_pendulum": {"e0": float(dp_energy(dp_s0)), "horizon": 100.0, "results": dp_results},
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("=== HÉNON-HEILES (T=%.1f, E0=%.6f) ===" % (args.horizon, hh_energy(hh_s0)))
    for name, runs in hh_results.items():
        for r in runs:
            print(f"  {name:10s} dt={r['dt']:<5} NFE={r['total_nfe']:7d} max|dE/E0|={r['max_rel_energy_err']:.3e} div={r['diverged']}")
    print("=== DOUBLE PENDULUM NON-SEPARABLE (T=100.0, E0=%.6f) ===" % dp_energy(dp_s0))
    for name, runs in dp_results.items():
        for r in runs:
            print(f"  {name:18s} dt={r['dt']:<5} NFE={r['total_nfe']:7d} max|dE/E0|={r['max_rel_energy_err']:.3e}")


if __name__ == "__main__":
    main()
