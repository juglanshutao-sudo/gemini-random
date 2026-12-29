#!/usr/bin/env python3
"""Hamiltonian Integrators & Benchmark Suite (V3):
- Separable Hénon-Heiles system: regular (E=1/12) + chaotic (E=1/8) + near-escape (E=1/6-1e-3)
  * Euler, RK4, FSAL Velocity Verlet (1 NFE/step), Yoshida-4 (3 NFE/step)
  * Cubic-Hermite O(dt^4) Poincare section crossing with interpolated px>0
- Non-separable Double Pendulum (T=500 long horizon):
  * RK4, Naive Split (counterexample), Tao (2016) Extended Phase-Space Explicit Symplectic (pyHamSys baseline),
    and Gauss-Legendre 2nd-order Implicit Midpoint with Newton-Raphson fallback & convergence telemetry.
"""
from __future__ import annotations
import math, json, argparse, pathlib
import numpy as np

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
    return np.array([-(x + 2.0 * x * y), -(y + x * x - y * y)], dtype=np.float64)

def hh_rhs(state: np.ndarray) -> np.ndarray:
    f = hh_force(state[:2])
    return np.array([state[2], state[3], f[0], f[1]], dtype=np.float64)

def step_euler_hh(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
    return s + dt * hh_rhs(s), 1

def step_rk4_hh(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
    k1 = hh_rhs(s)
    k2 = hh_rhs(s + 0.5 * dt * k1)
    k3 = hh_rhs(s + 0.5 * dt * k2)
    k4 = hh_rhs(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4), 4

def step_verlet_hh(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
    """FSAL Velocity Verlet: reuses cached force from previous step (1 NFE/step asymptotically)."""
    q = s[:2].copy()
    p = s[2:].copy()
    nfe = 0
    if "f" not in cache:
        cache["f"] = hh_force(q)
        nfe += 1
    p += 0.5 * dt * cache["f"]
    q += dt * p
    f_new = hh_force(q)
    nfe += 1
    p += 0.5 * dt * f_new
    cache["f"] = f_new
    return np.concatenate([q, p]), nfe

def step_yoshida4_hh(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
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
    cd, sd = math.cos(d), math.sin(d)
    denom = 1.0 + sd * sd
    T = (p1 * p1 + 2.0 * p2 * p2 - 2.0 * p1 * p2 * cd) / (2.0 * denom)
    V = -g * (2.0 * math.cos(th1) + math.cos(th2))
    return T + V

def dp_rhs(state: np.ndarray, g: float = 9.81) -> np.ndarray:
    th1, th2, p1, p2 = state
    d = th1 - th2
    cd, sd = math.cos(d), math.sin(d)
    denom = 1.0 + sd * sd
    dth1 = (p1 - p2 * cd) / denom
    dth2 = (2.0 * p2 - p1 * cd) / denom
    h1 = (p1 * p2 * sd) / denom
    h2 = ((p1 * p1 + 2.0 * p2 * p2 - 2.0 * p1 * p2 * cd) * sd * cd) / (denom * denom)
    dp1 = -2.0 * g * math.sin(th1) - h1 + h2
    dp2 = -g * math.sin(th2) + h1 - h2
    return np.array([dth1, dth2, dp1, dp2], dtype=np.float64)

def step_rk4_dp(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
    k1 = dp_rhs(s)
    k2 = dp_rhs(s + 0.5 * dt * k1)
    k3 = dp_rhs(s + 0.5 * dt * k2)
    k4 = dp_rhs(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4), 4

def step_naive_split_dp(s: np.ndarray, dt: float, cache: dict) -> tuple[np.ndarray, int]:
    rhs1 = dp_rhs(s)
    p_half = s[2:] + 0.5 * dt * rhs1[2:]
    rhs2 = dp_rhs(np.concatenate([s[:2], p_half]))
    q_new = s[:2] + dt * rhs2[:2]
    rhs3 = dp_rhs(np.concatenate([q_new, p_half]))
    p_new = p_half + 0.5 * dt * rhs3[2:]
    return np.concatenate([q_new, p_new]), 3

def step_tao2_dp(s: np.ndarray, dt: float, cache: dict, omega: float = 20.0) -> tuple[np.ndarray, int]:
    """Tao (2016) 2nd-order explicit symplectic integrator on extended phase space (pyHamSys baseline)."""
    if "ext" not in cache:
        cache["ext"] = (s[:2].copy(), s[2:].copy())  # (x, y) auxiliary copies
    q, p = s[:2].copy(), s[2:].copy()
    x, y = cache["ext"]
    # phi_A(dt/2): update p, x using (q, y)
    r1 = dp_rhs(np.concatenate([q, y]))
    p = p + 0.5 * dt * r1[2:]
    x = x + 0.5 * dt * r1[:2]
    # phi_B(dt/2): update q, y using (x, p)
    r2 = dp_rhs(np.concatenate([x, p]))
    q = q + 0.5 * dt * r2[:2]
    y = y + 0.5 * dt * r2[2:]
    # phi_C(dt): exact rotation coupling (q,p) and (x,y)
    c, sn = math.cos(2.0 * omega * dt), math.sin(2.0 * omega * dt)
    qp_sum, qp_diff = q + x, q - x
    py_sum, py_diff = p + y, p - y
    q_rot = 0.5 * (qp_sum + c * qp_diff + sn * py_diff)
    p_rot = 0.5 * (py_sum - sn * qp_diff + c * py_diff)
    x_rot = 0.5 * (qp_sum - c * qp_diff - sn * py_diff)
    y_rot = 0.5 * (py_sum + sn * qp_diff - c * py_diff)
    q, p, x, y = q_rot, p_rot, x_rot, y_rot
    # phi_B(dt/2)
    r3 = dp_rhs(np.concatenate([x, p]))
    q = q + 0.5 * dt * r3[:2]
    y = y + 0.5 * dt * r3[2:]
    # phi_A(dt/2)
    r4 = dp_rhs(np.concatenate([q, y]))
    p = p + 0.5 * dt * r4[2:]
    x = x + 0.5 * dt * r4[:2]
    cache["ext"] = (x, y)
    return np.concatenate([q, p]), 4

def step_implicit_midpoint_dp(s: np.ndarray, dt: float, cache: dict, tol: float = 1e-12, max_iter: int = 12) -> tuple[np.ndarray, int]:
    """Gauss-Legendre 2nd-order implicit midpoint with damped Newton-Raphson fallback & telemetry."""
    y = s + dt * dp_rhs(s)
    nfe = 1
    converged = False
    for _ in range(max_iter):
        mid = 0.5 * (s + y)
        y_next = s + dt * dp_rhs(mid)
        nfe += 1
        if np.max(np.abs(y_next - y)) < tol:
            y = y_next
            converged = True
            break
        y = y_next
    if not converged:
        # Damped Newton-Raphson fallback with finite-difference Jacobian
        eps = 1e-7
        for _ in range(6):
            mid = 0.5 * (s + y)
            f_mid = dp_rhs(mid)
            res = y - s - dt * f_mid
            nfe += 1
            if np.max(np.abs(res)) < tol:
                converged = True
                break
            J = np.eye(4)
            for j in range(4):
                d = np.zeros(4); d[j] = eps
                J[:, j] -= 0.5 * dt * (dp_rhs(mid + d) - f_mid) / eps
                nfe += 1
            try:
                step = np.linalg.solve(J, -res)
                y = y + step
            except np.linalg.LinAlgError:
                break
    if not converged:
        cache["non_converged"] = cache.get("non_converged", 0) + 1
    return y, nfe


def hermite_crossing(s_prev: np.ndarray, f_prev: np.ndarray, s_cur: np.ndarray, f_cur: np.ndarray, dt: float):
    """O(dt^4) cubic Hermite root-finding for x(theta)=0 on [0,1], verifying interpolated px(theta) > 0."""
    x0, x1 = s_prev[0], s_cur[0]
    v0, v1 = f_prev[0] * dt, f_cur[0] * dt
    if abs(x1 - x0) < 1e-15:
        return None
    # Bisection + Newton on cubic Hermite polynomial for x(u)
    u = -x0 / (x1 - x0)
    u = min(max(u, 0.0), 1.0)
    for _ in range(6):
        h00 = 2*u**3 - 3*u**2 + 1
        h10 = u**3 - 2*u**2 + u
        h01 = -2*u**3 + 3*u**2
        h11 = u**3 - u**2
        fx = h00*x0 + h10*v0 + h01*x1 + h11*v1
        dh00 = 6*u**2 - 6*u
        dh10 = 3*u**2 - 4*u + 1
        dh01 = -6*u**2 + 6*u
        dh11 = 3*u**2 - 2*u
        dfx = dh00*x0 + dh10*v0 + dh01*x1 + dh11*v1
        if abs(dfx) < 1e-14:
            break
        u = min(max(u - fx / dfx, 0.0), 1.0)
    h00 = 2*u**3 - 3*u**2 + 1
    h10 = u**3 - 2*u**2 + u
    h01 = -2*u**3 + 3*u**2
    h11 = u**3 - u**2
    s_cross = h00*s_prev + h10*(f_prev*dt) + h01*s_cur + h11*(f_cur*dt)
    if s_cross[2] > 0.0:
        return [round(float(s_cross[1]), 5), round(float(s_cross[3]), 5)]
    return None


def run_trajectory(step_fn, energy_fn, rhs_fn, s0: np.ndarray, dt: float, T: float, record_poincare: bool = False):
    steps = int(round(T / dt))
    s = s0.astype(np.float64).copy()
    e0 = energy_fn(s)
    max_rel_err = 0.0
    total_nfe = 0
    sample_stride = max(1, steps // 400)
    times, rel_errs = [0.0], [0.0]
    poincare = []
    diverged = False
    cache: dict = {}

    for i in range(1, steps + 1):
        s_prev = s
        s, nfe = step_fn(s, dt, cache)
        total_nfe += nfe
        if not np.all(np.isfinite(s)) or np.max(np.abs(s)) > 1e4:
            diverged = True
            max_rel_err = float("inf")
            break
        e = energy_fn(s)
        rel = abs(e - e0) / max(abs(e0), 1e-12)
        if rel > max_rel_err:
            max_rel_err = rel
        if i % sample_stride == 0:
            times.append(i * dt)
            rel_errs.append(rel)
        if record_poincare and s_prev[0] <= 0.0 < s[0]:
            pt = hermite_crossing(s_prev, rhs_fn(s_prev), s, rhs_fn(s), dt)
            if pt is not None:
                poincare.append(pt)

    # Compute linear drift slope (d|dE/E0|/dt) over sampled trajectory
    drift_slope = float("inf")
    if not diverged and len(times) > 2:
        t_arr = np.array(times)
        e_arr = np.array(rel_errs)
        drift_slope = float(np.polyfit(t_arr, e_arr, 1)[0])

    return {
        "dt": dt,
        "T": T,
        "steps": steps,
        "total_nfe": total_nfe,
        "e0": float(e0),
        "max_rel_energy_err": float(max_rel_err),
        "final_rel_energy_err": float(rel_errs[-1]) if not diverged else float("inf"),
        "drift_slope_per_t": drift_slope,
        "non_converged_steps": int(cache.get("non_converged", 0)),
        "diverged": diverged,
        "times": times,
        "rel_errs": rel_errs,
        "poincare": poincare[:500],
    }


def make_hh_ic(E_target: float, y0: float = 0.1) -> np.ndarray:
    px0 = math.sqrt(max(0.0, 2.0 * (E_target - 0.5 * y0 * y0 + (y0 ** 3) / 3.0)))
    return np.array([0.0, y0, px0, 0.0], dtype=np.float64)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/benchmark_results.json")
    parser.add_argument("--horizon", type=float, default=500.0)
    args = parser.parse_args()

    hh_s0 = make_hh_ic(1.0 / 12.0)
    hh_methods = {"euler": step_euler_hh, "rk4": step_rk4_hh, "verlet": step_verlet_hh, "yoshida4": step_yoshida4_hh}
    hh_dts = [0.02, 0.05, 0.1, 0.2]
    hh_results = {
        name: [run_trajectory(fn, hh_energy, hh_rhs, hh_s0, dt, args.horizon, record_poincare=(dt == 0.1)) for dt in hh_dts]
        for name, fn in hh_methods.items()
    }

    # V2 Stress Test: Chaotic Hénon-Heiles (E=1/8 and near-escape E=1/6-1e-3, T=1000, dt=0.1)
    hh_chaotic = {}
    for label, e_val in [("chaotic_1_8", 1.0 / 8.0), ("near_escape_1_6", 1.0 / 6.0 - 1e-3)]:
        s0_c = make_hh_ic(e_val, y0=0.05)
        hh_chaotic[label] = {
            name: run_trajectory(hh_methods[name], hh_energy, hh_rhs, s0_c, 0.1, 1000.0)
            for name in ("rk4", "verlet", "yoshida4")
        }

    # V2 Non-separable Double Pendulum: extended T=400 + Tao (2016) baseline
    dp_s0 = np.array([1.2, -0.6, 0.0, 0.0], dtype=np.float64)
    dp_methods = {
        "rk4": step_rk4_dp,
        "naive_split": step_naive_split_dp,
        "tao2_ext": step_tao2_dp,
        "implicit_midpoint": step_implicit_midpoint_dp,
    }
    dp_dts = [0.01, 0.02, 0.04]
    dp_results = {
        name: [run_trajectory(fn, dp_energy, dp_rhs, dp_s0, dt, 400.0) for dt in dp_dts]
        for name, fn in dp_methods.items()
    }

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "henon_heiles": {"e0": float(hh_energy(hh_s0)), "horizon": args.horizon, "results": hh_results},
        "henon_heiles_chaotic": hh_chaotic,
        "double_pendulum": {"e0": float(dp_energy(dp_s0)), "horizon": 400.0, "results": dp_results},
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("=== HÉNON-HEILES (T=%.1f, FSAL Verlet=1 NFE/step) ===" % args.horizon)
    for name, runs in hh_results.items():
        for r in runs:
            print(f"  {name:10s} dt={r['dt']:<5} NFE={r['total_nfe']:7d} max|dE/E0|={r['max_rel_energy_err']:.3e} slope={r['drift_slope_per_t']:+.2e} div={r['diverged']}")
    print("=== HÉNON-HEILES CHAOTIC / NEAR-ESCAPE (T=1000, dt=0.1) ===")
    for label, d in hh_chaotic.items():
        for name, r in d.items():
            print(f"  {label:16s} {name:9s} max|dE/E0|={r['max_rel_energy_err']:.3e} slope={r['drift_slope_per_t']:+.2e} div={r['diverged']}")
    print("=== DOUBLE PENDULUM NON-SEPARABLE (T=400.0, with Tao-2016 baseline) ===")
    for name, runs in dp_results.items():
        for r in runs:
            print(f"  {name:18s} dt={r['dt']:<5} NFE={r['total_nfe']:7d} max|dE/E0|={r['max_rel_energy_err']:.3e} slope={r['drift_slope_per_t']:+.2e} nonconv={r['non_converged_steps']} div={r['diverged']}")

if __name__ == "__main__":
    main()
