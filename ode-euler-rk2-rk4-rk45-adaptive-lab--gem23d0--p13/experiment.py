#!/usr/bin/env python3
"""Exploratory R&D Lab P13: Euler vs RK2 vs RK4 vs Adaptive RK45 (Dormand-Prince)."""
import argparse
import json
import math
import os
import random
import statistics
import time
from typing import Callable, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def integrate_euler(f: Callable, y0: List[float], t0: float, t1: float, steps: int) -> Tuple[List[float], int]:
    h = (t1 - t0) / steps
    y = list(y0)
    t = t0
    for _ in range(steps):
        dy = f(t, y)
        y = [y[i] + h * dy[i] for i in range(len(y))]
        t += h
    return y, steps


def integrate_rk2(f: Callable, y0: List[float], t0: float, t1: float, steps: int) -> Tuple[List[float], int]:
    h = (t1 - t0) / steps
    y = list(y0)
    t = t0
    for _ in range(steps):
        k1 = f(t, y)
        ym = [y[i] + 0.5 * h * k1[i] for i in range(len(y))]
        k2 = f(t + 0.5 * h, ym)
        y = [y[i] + h * k2[i] for i in range(len(y))]
        t += h
    return y, 2 * steps


def integrate_rk4(f: Callable, y0: List[float], t0: float, t1: float, steps: int) -> Tuple[List[float], int]:
    h = (t1 - t0) / steps
    y = list(y0)
    t = t0
    n = len(y)
    for _ in range(steps):
        k1 = f(t, y)
        k2 = f(t + 0.5 * h, [y[i] + 0.5 * h * k1[i] for i in range(n)])
        k3 = f(t + 0.5 * h, [y[i] + 0.5 * h * k2[i] for i in range(n)])
        k4 = f(t + h, [y[i] + h * k3[i] for i in range(n)])
        y = [y[i] + (h / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) for i in range(n)]
        t += h
    return y, 4 * steps


def integrate_rk45_dopri(f: Callable, y0: List[float], t0: float, t1: float, rtol: float = 1e-6, atol: float = 1e-8) -> Tuple[List[float], int]:
    """Dormand-Prince 5(4) adaptive Runge-Kutta with FSAL."""
    y = list(y0)
    n = len(y)
    t = t0
    h = min(0.05, (t1 - t0) * 0.05)
    k1 = f(t, y)
    fevals = 1

    while t < t1 - 1e-14:
        if t + h > t1:
            h = t1 - t
        k2 = f(t + h * (1/5), [y[i] + h * (1/5) * k1[i] for i in range(n)])
        k3 = f(t + h * (3/10), [y[i] + h * ((3/40)*k1[i] + (9/40)*k2[i]) for i in range(n)])
        k4 = f(t + h * (4/5), [y[i] + h * ((44/45)*k1[i] - (56/15)*k2[i] + (32/9)*k3[i]) for i in range(n)])
        k5 = f(t + h * (8/9), [y[i] + h * ((19372/6561)*k1[i] - (25360/2187)*k2[i] + (64448/6561)*k3[i] - (212/729)*k4[i]) for i in range(n)])
        k6 = f(t + h, [y[i] + h * ((9017/3168)*k1[i] - (355/33)*k2[i] + (46732/5247)*k3[i] + (49/176)*k4[i] - (5103/18656)*k5[i]) for i in range(n)])
        y5 = [y[i] + h * ((35/384)*k1[i] + (500/1113)*k3[i] + (125/192)*k4[i] - (2187/6784)*k5[i] + (11/84)*k6[i]) for i in range(n)]
        k7 = f(t + h, y5)
        fevals += 6

        # Error estimate |y5 - y4|
        err_sq = 0.0
        for i in range(n):
            e_i = h * ((71/57600)*k1[i] - (71/16695)*k3[i] + (71/1920)*k4[i] - (17253/339200)*k5[i] + (22/525)*k6[i] - (1/40)*k7[i])
            sc = atol + rtol * max(abs(y[i]), abs(y5[i]))
            err_sq += (e_i / sc) ** 2
        err = math.sqrt(err_sq / n)

        if err <= 1.0:
            t += h
            y = y5
            k1 = k7  # FSAL reuse
            fac = 0.9 * (err ** -0.2) if err > 1e-15 else 5.0
            h = h * min(5.0, max(0.2, fac))
        else:
            fac = 0.9 * (err ** -0.25)
            h = h * max(0.1, min(0.5, fac))
    return y, fevals


def harmonic_ode(omega: float):
    def f(t, y):
        return [y[1], -omega * omega * y[0]]
    return f


def vdp_ode(mu: float):
    def f(t, y):
        return [y[1], mu * (1.0 - y[0] * y[0]) * y[1] - y[0]]
    return f


def run_benchmark(out_dir: str) -> Dict:
    seeds = [301 + i for i in range(12)]

    # Experiment 1: Smooth Harmonic Oscillator at matched N_feval = 400 over T = 4*pi
    e_errs, rk2_errs, rk4_errs = [], [], []
    rk4_smooth_ms, rk45_smooth_ms = [], []
    for s in seeds:
        rng = random.Random(s)
        omega = rng.uniform(0.9, 1.3)
        y0 = [rng.uniform(0.8, 1.5), rng.uniform(-0.5, 0.5)]
        T = 4.0 * math.pi
        exact = [
            y0[0] * math.cos(omega * T) + (y0[1] / omega) * math.sin(omega * T),
            -y0[0] * omega * math.sin(omega * T) + y0[1] * math.cos(omega * T),
        ]
        f = harmonic_ode(omega)
        ye, _ = integrate_euler(f, y0, 0.0, T, 400)
        y2, _ = integrate_rk2(f, y0, 0.0, T, 200)
        t0 = time.perf_counter(); y4, _ = integrate_rk4(f, y0, 0.0, T, 100); rk4_smooth_ms.append((time.perf_counter() - t0) * 1000.0)
        t0 = time.perf_counter(); y45, _ = integrate_rk45_dopri(f, y0, 0.0, T, rtol=1e-6, atol=1e-8); rk45_smooth_ms.append((time.perf_counter() - t0) * 1000.0)
        e_errs.append(math.hypot(ye[0] - exact[0], ye[1] - exact[1]))
        rk2_errs.append(math.hypot(y2[0] - exact[0], y2[1] - exact[1]))
        rk4_errs.append(math.hypot(y4[0] - exact[0], y4[1] - exact[1]))

    # Experiment 2: Multiscale Van der Pol (mu = 5.0, T = 12.0) — fevals to reach error <= 1e-4 vs fine reference
    rk4_vdp_fevals, rk45_vdp_fevals = [], []
    for s in seeds:
        rng = random.Random(s + 999)
        mu = rng.uniform(4.8, 5.4)
        y0 = [rng.uniform(1.8, 2.2), rng.uniform(-0.2, 0.2)]
        T = 12.0
        f = vdp_ode(mu)
        ref, _ = integrate_rk45_dopri(f, y0, 0.0, T, rtol=1e-11, atol=1e-13)
        # Adaptive RK45 at target tolerance
        y45, fe45 = integrate_rk45_dopri(f, y0, 0.0, T, rtol=1e-5, atol=1e-7)
        err45 = math.hypot(y45[0] - ref[0], y45[1] - ref[1])
        # Find minimal fixed-step RK4 steps achieving <= max(1e-4, err45)
        target = max(1e-4, err45)
        fe4 = 0
        for steps in [200, 300, 400, 600, 800, 1000, 1400, 2000, 3000]:
            y4, fe = integrate_rk4(f, y0, 0.0, T, steps)
            if math.hypot(y4[0] - ref[0], y4[1] - ref[1]) <= target:
                fe4 = fe
                break
        if fe4 == 0:
            fe4 = 12000
        rk4_vdp_fevals.append(fe4)
        rk45_vdp_fevals.append(fe45)

    m_e = statistics.mean(e_errs)
    m_2 = statistics.mean(rk2_errs)
    m_4 = statistics.mean(rk4_errs)
    m_fe4 = statistics.mean(rk4_vdp_fevals)
    m_fe45 = statistics.mean(rk45_vdp_fevals)
    m_ms4 = statistics.mean(rk4_smooth_ms)
    m_ms45 = statistics.mean(rk45_smooth_ms)

    h1_rk2 = m_2 / m_4
    h1_eul = m_e / m_4
    h1_pass = (h1_rk2 >= 100.0) and (h1_eul >= 1e4)
    h2_ratio = m_fe4 / m_fe45
    h2_pass = h2_ratio >= 2.0
    h3_ratio = m_ms45 / m_ms4
    h3_pass = h3_ratio >= 1.2

    passed = sum([h1_pass, h2_pass, h3_pass])
    verdict = "成立" if passed == 3 else ("部分成立" if passed >= 1 else "已否证")

    res = {
        "seeds": seeds,
        "smooth_harmonic_400_feval": {
            "euler_err": float(f"{m_e:.6e}"),
            "rk2_err": float(f"{m_2:.6e}"),
            "rk4_err": float(f"{m_4:.6e}"),
            "rk4_wall_ms": round(m_ms4, 4),
            "rk45_wall_ms": round(m_ms45, 4),
        },
        "vdp_multiscale_fevals": {
            "rk4_fixed_mean_fevals": round(m_fe4, 1),
            "rk45_adaptive_mean_fevals": round(m_fe45, 1),
        },
        "hypotheses": {
            "H1_rk4_accuracy_ge_100x_rk2_and_1e4x_euler": {"pass": h1_pass, "vs_rk2": round(h1_rk2, 1), "vs_euler": round(h1_eul, 1)},
            "H2_vdp_rk45_feval_reduction_ge_2x": {"pass": h2_pass, "ratio": round(h2_ratio, 3)},
            "H3_smooth_rk4_wall_faster_ge_1.2x": {"pass": h3_pass, "ratio": round(h3_ratio, 3)},
        },
        "official_verdict": verdict,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    v_en = {"成立": "Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    # Left: Log error at 400 fevals
    ax = axes[0]
    algs = ["Euler\n(400 steps)", "RK2 Midpoint\n(200 steps)", "RK4\n(100 steps)"]
    errs = [m_e, m_2, m_4]
    bars = ax.bar(algs, errs, color=["#ef4444", "#f59e0b", "#10b981"], alpha=0.9, edgecolor="#0f172a")
    ax.set_yscale("log")
    ax.set_ylabel("Mean Global Error (log scale)")
    ax.set_title("Smooth Harmonic ODE (Matched 400 RHS Evals)", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_ylim(min(errs) * 0.2, max(errs) * 10)
    for b, v in zip(bars, errs):
        ax.text(b.get_x() + b.get_width()/2, v * 1.6, f"{v:.1e}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Right: Van der Pol fevals
    ax2 = axes[1]
    bars2 = ax2.bar(["Fixed-Step RK4", "Adaptive RK45\n(Dormand-Prince)"], [m_fe4, m_fe45], color=["#3b82f6", "#8b5cf6"], alpha=0.9, edgecolor="#0f172a")
    ax2.set_ylabel("Mean RHS Evaluations (12 seeds)")
    ax2.set_title("Multiscale Van der Pol (mu ~ 5.0) to Target Accuracy", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.set_ylim(0, max(m_fe4, m_fe45) * 1.25)
    for b, v in zip(bars2, [m_fe4, m_fe45]):
        ax2.text(b.get_x() + b.get_width()/2, v + max(m_fe4, m_fe45)*0.03, f"{v:.0f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"P13 ODE Integrators Lab (12 Seeds) — Verdict: {v_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    return res


def run_self_test() -> None:
    f = harmonic_ode(1.0)
    y4, _ = integrate_rk4(f, [1.0, 0.0], 0.0, 2 * math.pi, 200)
    y45, _ = integrate_rk45_dopri(f, [1.0, 0.0], 0.0, 2 * math.pi, rtol=1e-8, atol=1e-10)
    assert abs(y4[0] - 1.0) < 1e-6 and abs(y45[0] - 1.0) < 1e-7
    print("PASS P13 self-test: RK4 & Dormand-Prince RK45 match exact cos(2pi)=1.0.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        out = os.path.dirname(os.path.abspath(__file__))
        r = run_benchmark(out)
        print(json.dumps(r, indent=2, ensure_ascii=False))
