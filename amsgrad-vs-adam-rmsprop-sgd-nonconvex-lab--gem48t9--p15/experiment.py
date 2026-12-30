#!/usr/bin/env python3
"""
Batch 48 P15 Exploratory Lab (V3):
AMSGrad vs Adam, Bias-Corrected RMSProp, and Momentum SGD on:
  - Regime A: Periodic-Spike Stochastic Problem (Reddi et al., ICLR 2018)
  - Regime B: Genuinely Non-Convex Anisotropic Cosine-Barrier Landscape
    f(x) = sum_i w_i * (0.5 * x_i^2 + 0.8 * (1 - cos(2*x_i))), where f''(x_i) = w_i*(1 + 3.2*cos(2*x_i))
    reaches -2.2*w_i < 0 (strictly non-convex with multiple local barriers; global min x* = 0, f(0) = 0).
V3 fixes: genuine non-convexity in Regime B, per-optimizer LR tuning on held-out seed 4800,
consistent bias-correction in RMSProp, and full LR logging in results.json.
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
TUNE_SEED = 4800
T_CRIT = 2.201
T_STEPS = 1200
BETA1 = 0.9
BETA2 = 0.99
EPS = 1e-8
LR_GRID = [0.002, 0.005, 0.01, 0.02, 0.04, 0.08, 0.15]


def run_single_opt_regime_a(rng, opt, lr):
    d = 8
    C = 50
    c_spike = float(rng.uniform(58.0, 66.0))
    noise_seq = rng.normal(0.0, 0.25, size=(T_STEPS, d))
    x = rng.uniform(0.2, 0.8, size=d)
    m = np.zeros(d)
    v = np.zeros(d)
    v_hat = np.zeros(d)

    slope = (c_spike - (C - 1.0)) / C
    regret_sum = 0.0
    for t in range(T_STEPS):
        # Average expected regret R_T / T per Reddi et al. (ICLR 2018)
        regret_sum += slope * float(np.mean(x + 1.0))
        g = (np.full(d, c_spike) if (t + 1) % C == 0 else np.full(d, -1.0)) + noise_seq[t]
        if opt == "amsgrad":
            m = BETA1 * m + (1.0 - BETA1) * g
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            v_hat = np.maximum(v_hat, v)
            m_corr = m / (1.0 - BETA1 ** (t + 1))
            v_corr = v_hat / (1.0 - BETA2 ** (t + 1))
            x = np.clip(x - lr * m_corr / (np.sqrt(v_corr) + EPS), -1.0, 1.0)
        elif opt == "adam":
            m = BETA1 * m + (1.0 - BETA1) * g
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            m_corr = m / (1.0 - BETA1 ** (t + 1))
            v_corr = v / (1.0 - BETA2 ** (t + 1))
            x = np.clip(x - lr * m_corr / (np.sqrt(v_corr) + EPS), -1.0, 1.0)
        elif opt == "rmsprop":
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            v_corr = v / (1.0 - BETA2 ** (t + 1))
            x = np.clip(x - lr * g / (np.sqrt(v_corr) + EPS), -1.0, 1.0)
        elif opt == "momentum_sgd":
            m = BETA1 * m + g
            x = np.clip(x - lr * m, -1.0, 1.0)

    return float(regret_sum / T_STEPS)


def run_single_opt_regime_b(rng, opt, lr):
    """
    Genuinely non-convex landscape:
      f(x) = sum_i w_i * (0.5*x_i^2 + 0.8*(1 - cos(2*x_i)))
      f'(x_i) = w_i * (x_i + 1.6*sin(2*x_i))
      f''(x_i) = w_i * (1 + 3.2*cos(2*x_i)) -> negative in intervals around (k+0.5)*pi!
    """
    d = 12
    w = np.geomspace(0.25, 4.0, d)
    x = rng.uniform(4.0, 6.5, size=d) * rng.choice([-1.0, 1.0], size=d)
    noise_seq = rng.normal(0.0, 0.12, size=(T_STEPS, d))
    m = np.zeros(d)
    v = np.zeros(d)
    v_hat = np.zeros(d)

    for t in range(T_STEPS):
        scale = 1.0 / (1.0 + 0.01 * t)
        g = w * (x + 1.6 * np.sin(2.0 * x)) + noise_seq[t] * scale
        if opt == "amsgrad":
            m = BETA1 * m + (1.0 - BETA1) * g
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            v_hat = np.maximum(v_hat, v)
            m_corr = m / (1.0 - BETA1 ** (t + 1))
            v_corr = v_hat / (1.0 - BETA2 ** (t + 1))
            x = x - lr * m_corr / (np.sqrt(v_corr) + EPS)
        elif opt == "adam":
            m = BETA1 * m + (1.0 - BETA1) * g
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            m_corr = m / (1.0 - BETA1 ** (t + 1))
            v_corr = v / (1.0 - BETA2 ** (t + 1))
            x = x - lr * m_corr / (np.sqrt(v_corr) + EPS)
        elif opt == "rmsprop":
            v = BETA2 * v + (1.0 - BETA2) * (g * g)
            v_corr = v / (1.0 - BETA2 ** (t + 1))
            x = x - lr * g / (np.sqrt(v_corr) + EPS)
        elif opt == "momentum_sgd":
            m = BETA1 * m + g
            x = x - lr * m

    val = float(np.sum(w * (0.5 * x * x + 0.8 * (1.0 - np.cos(2.0 * x)))))
    return min(val, 1e6) if math.isfinite(val) else 1e6


def tune_lrs(regime_fn, stream_id):
    best_lrs = {}
    for opt in ["amsgrad", "adam", "rmsprop", "momentum_sgd"]:
        best_val = float("inf")
        best_lr = LR_GRID[0]
        for lr in LR_GRID:
            rng = np.random.default_rng(TUNE_SEED * 10 + stream_id)
            val = regime_fn(rng, opt, lr)
            if val < best_val:
                best_val = val
                best_lr = lr
        best_lrs[opt] = best_lr
    return best_lrs


def paired_t_stats(vals_a, vals_b):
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
        "amsgrad_significantly_better": bool(dm < -1e-3 and t_stat < -T_CRIT),
        "baseline_significantly_better": bool(dm > 1e-3 and t_stat > T_CRIT),
    }


def run_experiment():
    t0 = time.perf_counter()
    methods = ["amsgrad", "adam", "rmsprop", "momentum_sgd"]
    tuned_a = tune_lrs(run_single_opt_regime_a, 1)
    tuned_b = tune_lrs(run_single_opt_regime_b, 2)

    regimes = {
        "regime_a_periodic_spike": {m: [] for m in methods},
        "regime_b_nonconvex_barriers": {m: [] for m in methods},
    }
    floor_hits = {r: {m: 0 for m in methods} for r in regimes}
    FLOOR = 1e-10

    for seed in SEEDS:
        for m in methods:
            rng_a = np.random.default_rng(seed * 10 + 1)
            val_a = run_single_opt_regime_a(rng_a, m, tuned_a[m])
            if val_a <= FLOOR:
                floor_hits["regime_a_periodic_spike"][m] += 1
            regimes["regime_a_periodic_spike"][m].append(math.log10(max(val_a, FLOOR)))

            rng_b = np.random.default_rng(seed * 10 + 2)
            val_b = run_single_opt_regime_b(rng_b, m, tuned_b[m])
            if val_b <= FLOOR:
                floor_hits["regime_b_nonconvex_barriers"][m] += 1
            regimes["regime_b_nonconvex_barriers"][m].append(math.log10(max(val_b, FLOOR)))

    summary = {}
    for rname, m_dict in regimes.items():
        means = {m: round(float(np.mean(v)), 4) for m, v in m_dict.items()}
        stds = {m: round(float(np.std(v, ddof=1)), 4) for m, v in m_dict.items()}
        comps = {f"amsgrad_vs_{base}": paired_t_stats(m_dict["amsgrad"], m_dict[base]) for base in ["adam", "rmsprop", "momentum_sgd"]}
        summary[rname] = {
            "tuned_lrs": tuned_a if rname == "regime_a_periodic_spike" else tuned_b,
            "mean_log10_subopt": means,
            "std_log10_subopt": stds,
            "floor_censoring_hits": floor_hits[rname],
            "paired_tests": comps,
        }

    a_wins_all = all(v["amsgrad_significantly_better"] for v in summary["regime_a_periodic_spike"]["paired_tests"].values())
    b_wins_all = all(v["amsgrad_significantly_better"] for v in summary["regime_b_nonconvex_barriers"]["paired_tests"].values())
    a_wins_any = any(v["amsgrad_significantly_better"] for v in summary["regime_a_periodic_spike"]["paired_tests"].values())
    b_wins_any = any(v["amsgrad_significantly_better"] for v in summary["regime_b_nonconvex_barriers"]["paired_tests"].values())

    if a_wins_all and b_wins_all:
        verdict_zh, verdict_en = "成立", "SUPPORTED"
    elif a_wins_all and not b_wins_all:
        verdict_zh, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif a_wins_any or b_wins_any:
        verdict_zh, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_zh, verdict_en = "已否证", "REFUTED"

    out = {
        "project_id": "amsgrad-vs-adam-rmsprop-sgd-nonconvex-lab--gem48t9--p15",
        "budget": {
            "t_steps": T_STEPS,
            "beta1": BETA1,
            "beta2": BETA2,
            "lr_grid": LR_GRID,
            "tune_seed": TUNE_SEED,
            "tuned_lrs_regime_a": tuned_a,
            "tuned_lrs_regime_b": tuned_b,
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
    labels = ["AMSGrad", "Adam", "RMSProp (BC)", "Momentum SGD"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    titles = [
        "Regime A: Periodic-Spike (Reddi 2018, Tuned LR)",
        "Regime B: Non-Convex Cosine Barriers (Tuned LR)",
    ]
    for ax, (rkey, title) in zip(axes, zip(["regime_a_periodic_spike", "regime_b_nonconvex_barriers"], titles)):
        m_means = [summary[rkey]["mean_log10_subopt"][m] for m in methods]
        m_stds = [summary[rkey]["std_log10_subopt"][m] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, m_means, yerr=m_stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(0, color="#64748b", linewidth=0.7, linestyle="--")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9.0)
        ax.set_ylabel("Mean log10(Suboptimality) (Lower is Better)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        ax.margins(y=0.14)
        for bar, val in zip(bars, m_means):
            ax.text(bar.get_x() + bar.get_width() / 2.0, val * 0.5, f"{val:.2f}", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#ffffff")

    fig.suptitle(f"P15 AMSGrad vs Adaptive Optimizers (V3, Tuned LR) | Verdict: {verdict_en} (12 seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_experiment()
