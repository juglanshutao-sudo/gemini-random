#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Long-Horizon Hamiltonian Energy Conservation —
Classic RK4 vs Velocity Verlet (Symplectic 2nd-Order) vs Yoshida 4th-Order Symplectic vs Explicit Euler.

Preregistered Hypotheses:
- H1 (Long-Horizon Eccentric Kepler Orbit, e=0.6, dt=0.05, 50,000 steps across 12 initial-phase seeds):
  Velocity Verlet and Yoshida-4 exhibit bounded zero-secular-drift relative energy error
  (final |ΔE/E0| <= 5e-2 for Verlet and <= 1e-4 for Yoshida-4), whereas RK4 suffers monotonic
  secular energy dissipation exceeding Yoshida-4 by >= 100×.
- H2 (Short-Horizon Local Accuracy at T=10, dt=0.05):
  RK4 beats 2nd-order Velocity Verlet by >= 10× lower position L2 error, while Yoshida-4 beats both
  Velocity Verlet and RK4 on long-horizon energy conservation.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def kepler_accel(q: np.ndarray) -> np.ndarray:
    r2 = float(q[0] * q[0] + q[1] * q[1])
    inv_r3 = 1.0 / (r2 * math.sqrt(r2))
    return np.array([-q[0] * inv_r3, -q[1] * inv_r3], dtype=np.float64)


def kepler_energy(q: np.ndarray, p: np.ndarray) -> float:
    return 0.5 * float(p[0] * p[0] + p[1] * p[1]) - 1.0 / math.hypot(float(q[0]), float(q[1]))


def step_euler(q: np.ndarray, p: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    a = kepler_accel(q)
    return q + dt * p, p + dt * a


def step_verlet(q: np.ndarray, p: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    a0 = kepler_accel(q)
    p_half = p + 0.5 * dt * a0
    q_new = q + dt * p_half
    a1 = kepler_accel(q_new)
    return q_new, p_half + 0.5 * dt * a1


# Yoshida 4th-order symplectic coefficients
_CBRT2 = 2.0 ** (1.0 / 3.0)
_W1 = 1.0 / (2.0 - _CBRT2)
_W0 = -_CBRT2 / (2.0 - _CBRT2)
_C = (0.5 * _W1, 0.5 * (_W0 + _W1), 0.5 * (_W0 + _W1), 0.5 * _W1)
_D = (_W1, _W0, _W1)


def step_yoshida4(q: np.ndarray, p: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    q = q + _C[0] * dt * p
    p = p + _D[0] * dt * kepler_accel(q)
    q = q + _C[1] * dt * p
    p = p + _D[1] * dt * kepler_accel(q)
    q = q + _C[2] * dt * p
    p = p + _D[2] * dt * kepler_accel(q)
    q = q + _C[3] * dt * p
    return q, p


def step_rk4(q: np.ndarray, p: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    k1q, k1p = p, kepler_accel(q)
    q2, p2 = q + 0.5 * dt * k1q, p + 0.5 * dt * k1p
    k2q, k2p = p2, kepler_accel(q2)
    q3, p3 = q + 0.5 * dt * k2q, p + 0.5 * dt * k2p
    k3q, k3p = p3, kepler_accel(q3)
    q4, p4 = q + dt * k3q, p + dt * k3p
    k4q, k4p = p4, kepler_accel(q4)
    return (
        q + (dt / 6.0) * (k1q + 2 * k2q + 2 * k3q + k4q),
        p + (dt / 6.0) * (k1p + 2 * k2p + 2 * k3p + k4p),
    )


def integrate(q0: np.ndarray, p0: np.ndarray, dt: float, steps: int, fn) -> tuple[np.ndarray, float, float]:
    q, p = q0.copy(), p0.copy()
    e0 = kepler_energy(q, p)
    max_rel = 0.0
    for _ in range(steps):
        q, p = fn(q, p, dt)
        r = math.hypot(float(q[0]), float(q[1]))
        if r < 1e-4 or r > 1e4 or not math.isfinite(r):
            return q, 1.0, 1.0
        rel = abs((kepler_energy(q, p) - e0) / e0)
        if rel > max_rel:
            max_rel = rel
    final_rel = abs((kepler_energy(q, p) - e0) / e0)
    return q, max_rel, final_rel


def run_experiment(n_seeds: int = 12) -> dict:
    dt = 0.05
    long_steps = 50000
    short_steps = 200  # T = 10.0
    methods = [("Yoshida4", step_yoshida4), ("Verlet", step_verlet), ("RK4", step_rk4), ("Euler", step_euler)]
    long_err = {m: [] for m, _ in methods}
    short_pos_err = {m: [] for m, _ in methods}

    for seed in range(n_seeds):
        # Eccentric Kepler orbit e = 0.6 rotated by seed-dependent angle
        e = 0.6
        ang = seed * (2.0 * math.pi / n_seeds)
        c, s = math.cos(ang), math.sin(ang)
        r0 = 1.0 - e
        v0 = math.sqrt((1.0 + e) / (1.0 - e))
        q0 = np.array([r0 * c, r0 * s], dtype=np.float64)
        p0 = np.array([-v0 * s, v0 * c], dtype=np.float64)

        # Reference short-horizon solution with tiny dt = 0.001
        q_ref, _, _ = integrate(q0, p0, 0.001, short_steps * 50, step_yoshida4)

        for mname, fn in methods:
            qs, _, _ = integrate(q0, p0, dt, short_steps, fn)
            short_pos_err[mname].append(float(np.linalg.norm(qs - q_ref)))
            _, _, f_rel = integrate(q0, p0, dt, long_steps, fn)
            long_err[mname].append(f_rel)

    summary: dict = {"config": {"n_seeds": n_seeds, "eccentricity": 0.6, "dt": dt, "long_steps": long_steps, "short_T": 10.0}, "methods": {}}
    for mname, _ in methods:
        summary["methods"][mname] = {
            "long_final_rel_energy_err": float(np.mean(long_err[mname])),
            "short_pos_l2_err": float(np.mean(short_pos_err[mname])),
        }

    m = summary["methods"]
    summary["derived"] = {
        "h1_verlet_long_rel_err": round(m["Verlet"]["long_final_rel_energy_err"], 6),
        "h1_yoshida4_long_rel_err": float(f"{m['Yoshida4']['long_final_rel_energy_err']:.3e}"),
        "h1_rk4_long_rel_err": round(m["RK4"]["long_final_rel_energy_err"], 6),
        "h1_rk4_vs_yoshida4_drift_ratio_x": round(m["RK4"]["long_final_rel_energy_err"] / max(1e-15, m["Yoshida4"]["long_final_rel_energy_err"]), 1),
        "h2_verlet_vs_rk4_short_pos_ratio_x": round(m["Verlet"]["short_pos_l2_err"] / max(1e-15, m["RK4"]["short_pos_l2_err"]), 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [
        ("Yoshida4", "#16a34a", "Yoshida-4\n(Symplectic)"),
        ("Verlet", "#2563eb", "Velocity\nVerlet"),
        ("RK4", "#f59e0b", "Classic\nRK4"),
        ("Euler", "#dc2626", "Explicit\nEuler"),
    ]
    # Panel 1: Long-horizon energy error (log scale)
    y1 = [max(1e-12, summary["methods"][m]["long_final_rel_energy_err"]) for m, _, _ in methods]
    b1 = ax1.bar([l for _, _, l in methods], y1, color=[c for _, c, _ in methods])
    ax1.set_yscale("log")
    for b, v in zip(b1, y1):
        ax1.text(b.get_x() + b.get_width() / 2, v * 1.45, f"{v:.1e}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax1.set_ylim(min(y1) * 0.2, max(y1) * 10.0)
    ax1.set_ylabel("Final Relative Energy Error |ΔE / E₀| (log)")
    ax1.set_title("Long-Horizon Energy Drift (50,000 Steps, e=0.6)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    # Panel 2: Short-horizon position L2 error (log scale)
    y2 = [max(1e-12, summary["methods"][m]["short_pos_l2_err"]) for m, _, _ in methods]
    b2 = ax2.bar([l for _, _, l in methods], y2, color=[c for _, c, _ in methods])
    ax2.set_yscale("log")
    for b, v in zip(b2, y2):
        ax2.text(b.get_x() + b.get_width() / 2, v * 1.45, f"{v:.1e}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax2.set_ylim(min(y2) * 0.2, max(y2) * 10.0)
    ax2.set_ylabel("Position L2 Error at T = 10 (log)")
    ax2.set_title("Short-Horizon Trajectory Accuracy (T = 10, dt = 0.05)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Hamiltonian Kepler Orbit Integrators: Symplectic vs Non-Symplectic (12 Phase Seeds)", fontsize=10.4, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    q0 = np.array([0.4, 0.0], dtype=np.float64)
    p0 = np.array([0.0, 2.0], dtype=np.float64)
    _, max_y4, e_y4 = integrate(q0, p0, 0.01, 2000, step_yoshida4)
    assert max_y4 < 1e-6, f"Yoshida-4 dt=0.01 max energy drift too high: {max_y4}"
    _, _, e_v = integrate(q0, p0, 0.02, 2000, step_verlet)
    assert e_v < 5e-3, f"Verlet dt=0.02 energy drift too high: {e_v}"
    print(f"integrator_drift_lab self-test: PASS (Yoshida-4 dt=0.01 max|dE/E0|={max_y4:.2e}, Verlet={e_v:.2e})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
