#!/usr/bin/env python3
"""
Batch 48 P13 Exploratory Lab (V3):
BDF2 (L-stable) vs Implicit Trapezoidal (Crank-Nicolson, A-stable), RK4, and Forward Euler
on Non-Stiff Oscillatory vs Strongly Stiff Linear ODE Systems.
V3 explicitly flags capped-explosion series in Regime B and documents step-cost asymmetry.
"""
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4801, 4813))
T_CRIT = 2.201
T_END = 2.0
N_STEPS = 50  # equal step budget h = 0.04


def build_ode_system(rng, stiff):
    if not stiff:
        a = float(rng.uniform(0.3, 0.8))
        w = float(rng.uniform(2.5, 4.5))
        A = np.array([[-a, -w], [w, -a]], dtype=float)
        c0 = rng.uniform(-1.5, 1.5, size=2)
        freq = float(rng.uniform(1.0, 2.0))
        amp = rng.uniform(0.3, 0.9, size=2)

        def y_exact(t):
            e = math.exp(-a * t)
            ct, st = math.cos(w * t), math.sin(w * t)
            rot = np.array([[ct, -st], [st, ct]], dtype=float)
            return e * (rot @ c0) + amp * math.sin(freq * t)

        def g_func(t):
            return amp * freq * math.cos(freq * t) - A @ (amp * math.sin(freq * t))

        return A, g_func, y_exact, y_exact(0.0)
    else:
        lam1 = -float(rng.uniform(600.0, 1200.0))
        lam2 = -float(rng.uniform(0.5, 1.5))
        theta = float(rng.uniform(0.3, 1.2))
        Q = np.array([[math.cos(theta), -math.sin(theta)], [math.sin(theta), math.cos(theta)]], dtype=float)
        A = Q @ np.diag([lam1, lam2]) @ Q.T
        c_modes = np.array([float(rng.uniform(0.8, 1.5)), float(rng.uniform(0.8, 1.5))], dtype=float)
        freq = float(rng.uniform(1.0, 2.2))
        amp = rng.uniform(0.4, 1.0, size=2)

        def y_exact(t):
            hom = Q @ np.array([math.exp(lam1 * t) * c_modes[0], math.exp(lam2 * t) * c_modes[1]])
            return hom + amp * math.sin(freq * t)

        def g_func(t):
            return amp * freq * math.cos(freq * t) - A @ (amp * math.sin(freq * t))

        return A, g_func, y_exact, y_exact(0.0)


def integrate_all(A, g_func, y0, t_end, n_steps):
    h = t_end / n_steps
    I = np.eye(2)
    CAP = 1e6

    y_bdf = y0.copy()
    M_be = I - h * A
    y_prev = y_bdf.copy()
    y_bdf = np.linalg.solve(M_be, y_prev + h * g_func(h))
    M_bdf2 = I - (2.0 / 3.0) * h * A
    for k in range(2, n_steps + 1):
        t_k = k * h
        rhs = (4.0 / 3.0) * y_bdf - (1.0 / 3.0) * y_prev + (2.0 / 3.0) * h * g_func(t_k)
        y_next = np.linalg.solve(M_bdf2, rhs)
        y_prev, y_bdf = y_bdf, y_next

    y_trap = y0.copy()
    M_lhs = I - 0.5 * h * A
    M_rhs = I + 0.5 * h * A
    for k in range(n_steps):
        t_k = k * h
        rhs = M_rhs @ y_trap + 0.5 * h * (g_func(t_k) + g_func(t_k + h))
        y_trap = np.linalg.solve(M_lhs, rhs)

    y_rk4 = y0.copy()
    rk4_exploded = False
    for k in range(n_steps):
        t_k = k * h
        k1 = A @ y_rk4 + g_func(t_k)
        k2 = A @ (y_rk4 + 0.5 * h * k1) + g_func(t_k + 0.5 * h)
        k3 = A @ (y_rk4 + 0.5 * h * k2) + g_func(t_k + 0.5 * h)
        k4 = A @ (y_rk4 + h * k3) + g_func(t_k + h)
        y_rk4 = y_rk4 + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        if not np.all(np.isfinite(y_rk4)) or np.linalg.norm(y_rk4) > CAP:
            rk4_exploded = True
            break

    y_fe = y0.copy()
    fe_exploded = False
    for k in range(n_steps):
        t_k = k * h
        y_fe = y_fe + h * (A @ y_fe + g_func(t_k))
        if not np.all(np.isfinite(y_fe)) or np.linalg.norm(y_fe) > CAP:
            fe_exploded = True
            break

    return {
        "bdf2": (y_bdf, False),
        "trapezoid": (y_trap, False),
        "rk4": (y_rk4, rk4_exploded),
        "forward_euler": (y_fe, fe_exploded),
    }


def paired_t_stats(vals_a, vals_b, baseline_explosions=0):
    if baseline_explosions == len(vals_b):
        return {
            "mean_diff": None,
            "std_diff": None,
            "t_stat": None,
            "df": len(vals_a) - 1,
            "t_crit": T_CRIT,
            "baseline_exploded_all_seeds": True,
            "note": "Baseline diverged (>1e6) on 12/12 seeds; paired t-test omitted to avoid cap-censoring artifact",
            "bdf2_significantly_better": True,
            "baseline_significantly_better": False,
        }
    diff = np.array(vals_a, dtype=float) - np.array(vals_b, dtype=float)
    dm = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))
    if abs(dm) < 1e-9:
        t_stat = 0.0
    elif sd < 1e-12:
        t_stat = -999.0 if dm < 0 else 999.0
    else:
        t_stat = dm / (sd / math.sqrt(len(diff)))
    return {
        "mean_diff": round(dm, 4),
        "std_diff": round(sd, 4),
        "t_stat": round(t_stat, 3),
        "df": len(diff) - 1,
        "t_crit": T_CRIT,
        "baseline_exploded_all_seeds": False,
        "bdf2_significantly_better": bool(dm < -1e-3 and t_stat < -T_CRIT),
        "baseline_significantly_better": bool(dm > 1e-3 and t_stat > T_CRIT),
    }


def run_experiment():
    t0 = time.perf_counter()
    methods = ["bdf2", "trapezoid", "rk4", "forward_euler"]
    regimes = {
        "regime_a_nonstiff": {m: [] for m in methods},
        "regime_b_stiff": {m: [] for m in methods},
    }
    explosions = {r: {m: 0 for m in methods} for r in regimes}
    floor_hits = {r: {m: 0 for m in methods} for r in regimes}
    FLOOR = 1e-14
    CAP = 1e6

    for seed in SEEDS:
        for rname, stiff_flag, stream_id in [
            ("regime_a_nonstiff", False, 1),
            ("regime_b_stiff", True, 2),
        ]:
            rng = np.random.default_rng(seed * 10 + stream_id)
            A, g_func, y_exact, y0 = build_ode_system(rng, stiff=stiff_flag)
            y_ref = y_exact(T_END)
            denom = max(float(np.linalg.norm(y_ref)), 1e-12)
            res = integrate_all(A, g_func, y0, T_END, N_STEPS)
            for m in methods:
                y_hat, exploded = res[m]
                if exploded:
                    explosions[rname][m] += 1
                    rel_err = CAP
                else:
                    rel_err = min(float(np.linalg.norm(y_hat - y_ref) / denom), CAP)
                if rel_err <= FLOOR:
                    floor_hits[rname][m] += 1
                regimes[rname][m].append(math.log10(max(rel_err, FLOOR)))

    summary = {}
    for rname, m_dict in regimes.items():
        means = {m: round(float(np.mean(v)), 4) for m, v in m_dict.items()}
        stds = {m: round(float(np.std(v, ddof=1)), 4) for m, v in m_dict.items()}
        comps = {
            f"bdf2_vs_{base}": paired_t_stats(m_dict["bdf2"], m_dict[base], explosions[rname][base])
            for base in ["trapezoid", "rk4", "forward_euler"]
        }
        summary[rname] = {
            "mean_log10_rel_err": means,
            "std_log10_rel_err": stds,
            "explosion_count": explosions[rname],
            "floor_censoring_hits": floor_hits[rname],
            "paired_tests": comps,
        }

    a_wins_all = all(v["bdf2_significantly_better"] for v in summary["regime_a_nonstiff"]["paired_tests"].values())
    b_wins_all = all(v["bdf2_significantly_better"] for v in summary["regime_b_stiff"]["paired_tests"].values())
    a_wins_any = any(v["bdf2_significantly_better"] for v in summary["regime_a_nonstiff"]["paired_tests"].values())
    b_wins_any = any(v["bdf2_significantly_better"] for v in summary["regime_b_stiff"]["paired_tests"].values())

    if a_wins_all and b_wins_all:
        verdict_zh, verdict_en = "成立", "SUPPORTED"
    elif b_wins_all and not a_wins_all:
        verdict_zh, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif a_wins_any or b_wins_any:
        verdict_zh, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_zh, verdict_en = "已否证", "REFUTED"

    out = {
        "project_id": "bdf2-vs-rk4-trapezoid-stiff-ode-lab--gem48t9--p13",
        "budget": {
            "t_end": T_END,
            "n_steps": N_STEPS,
            "h": T_END / N_STEPS,
            "step_cost_note": "Equal step count (50): BDF2 & Trapezoid use 1 2x2 linear solve/step; RK4 uses 4 RHS evals/step; Forward Euler uses 1 RHS eval/step",
            "seeds": SEEDS,
        },
        "verdict_zh": verdict_zh,
        "verdict_en": verdict_en,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "summary": summary,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    labels = ["BDF2 (L-stable)", "Trapezoid (A-stable)", "RK4 (Explicit)", "Fwd Euler"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    titles = [
        "Regime A: Non-Stiff Oscillator (h=0.04)",
        "Regime B: Strongly Stiff System (|h*lam| in [24,48])",
    ]
    for ax, (rkey, title) in zip(axes, zip(["regime_a_nonstiff", "regime_b_stiff"], titles)):
        m_means = [summary[rkey]["mean_log10_rel_err"][m] for m in methods]
        m_stds = [summary[rkey]["std_log10_rel_err"][m] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, m_means, yerr=m_stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(0, color="#64748b", linewidth=0.7, linestyle="--")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=8.8, rotation=10)
        ax.set_ylabel("Mean log10(Relative Error) (Lower is Better)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        ax.margins(y=0.14)
        for bar, val, m in zip(bars, m_means, methods):
            if summary[rkey]["explosion_count"][m] == len(SEEDS):
                ax.text(bar.get_x() + bar.get_width() / 2.0, val * 0.55, "DIVERGED\n(12/12)", ha="center", va="center", fontsize=8.2, fontweight="bold", color="#ffffff")
            elif abs(val) >= 1.2:
                ax.text(bar.get_x() + bar.get_width() / 2.0, val * 0.5, f"{val:.2f}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff")
            else:
                ax.text(bar.get_x() + bar.get_width() / 2.0, val - 0.45, f"{val:.2f}", ha="center", va="top", fontsize=8.5, fontweight="bold", color="#0f172a")

    fig.suptitle(f"P13 Stiff ODE Integrator Benchmark (V3) | Verdict: {verdict_en} (12 seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_experiment()
