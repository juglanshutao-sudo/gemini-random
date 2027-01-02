"""Run multi-seed bandit benchmark across Stationary, Abrupt Shift & Sinusoidal Drift (V2)."""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy.stats import t as student_t
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bandits import (
    StationaryEnv,
    AbruptShiftEnv,
    SinusoidalDriftEnv,
    EpsilonGreedy,
    UCB1,
    DiscountedUCB,
    SlidingWindowUCB,
    ThompsonSampling,
    DiscountedTS,
    run_trial,
)

# Matched effective horizon H_eff = 200 (gamma = 1 - 1/200 = 0.995, tau = 200) and xi = 0.6 (> 0.5)
POLICIES = [
    ("EpsGreedy", EpsilonGreedy, {"eps": 0.1}),
    ("UCB1", UCB1, {"c": math.sqrt(2.0)}),
    ("D-UCB(0.995)", DiscountedUCB, {"gamma": 0.995, "xi": 0.6, "B": 0.5}),
    ("SW-UCB(200)", SlidingWindowUCB, {"tau": 200, "xi": 0.6}),
    ("TS", ThompsonSampling, {}),
    ("D-TS(0.995)", DiscountedTS, {"gamma": 0.995}),
]


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    envs = [
        StationaryEnv(horizon=2400, n_arms=6),
        AbruptShiftEnv(horizon=2400, n_arms=6),
        SinusoidalDriftEnv(horizon=2400, n_arms=6),
    ]
    seeds = list(range(100, 120))  # 20 seeds
    t_crit = float(student_t.ppf(0.975, df=len(seeds) - 1))

    summary_rows = []
    curves = {}
    for env in envs:
        curves[env.name] = {}
        for label, cls, kwargs in POLICIES:
            regrets, opt_rates = [], []
            for s in seeds:
                r, o = run_trial(env, cls, kwargs, seed=s)
                regrets.append(r)
                opt_rates.append(o)
            reg_mat = np.vstack(regrets)
            opt_mat = np.vstack(opt_rates)
            mean_reg = reg_mat.mean(axis=0)
            ci95 = t_crit * reg_mat.std(axis=0, ddof=1) / np.sqrt(len(seeds))
            curves[env.name][label] = (mean_reg, ci95)

            if env.name == "abrupt_shift":
                # Mean recovery optimal-arm rate in the 200 steps after each breakpoint
                rec_rate = round(float(0.5 * (opt_mat[:, 800:1000].mean() + opt_mat[:, 1600:1800].mean()) * 100.0), 2)
            else:
                rec_rate = None

            summary_rows.append({
                "env": env.name,
                "policy": label,
                "seeds": len(seeds),
                "horizon": env.horizon,
                "final_regret_mean": round(float(mean_reg[-1]), 2),
                "final_regret_ci95_t": round(float(ci95[-1]), 2),
                "opt_arm_rate_pct": round(float(opt_mat.mean() * 100.0), 2),
                "post_bp_200_opt_rate_pct": rec_rate,
            })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"t_critical_95": round(t_crit, 4), "results": summary_rows}, f, indent=2)
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8), dpi=150)
    colors = ["#7f8c8d", "#c0392b", "#2980b9", "#16a085", "#e67e22", "#8e44ad"]
    t_axis = np.arange(2400)
    titles = {
        "stationary_control": "Stationary Control (Forgetting Cost)",
        "abrupt_shift": "Abrupt Sleeper-Arm Shifts",
        "sinusoidal_drift": "Smooth Sinusoidal Drift",
    }
    for ax, env in zip(axes, envs):
        for (label, _, _), col in zip(POLICIES, colors):
            m, ci = curves[env.name][label]
            ax.plot(t_axis, m, label=label, color=col, linewidth=1.9)
            ax.fill_between(t_axis, m - ci, m + ci, color=col, alpha=0.14)
        if env.name == "abrupt_shift":
            for bp in [800, 1600]:
                ax.axvline(bp, color="#333333", linestyle="--", linewidth=1.0, alpha=0.6)
        ax.set_title(titles[env.name], fontsize=10.5)
        ax.set_xlabel("Time Step t")
        ax.set_ylabel("Cumulative Pseudo-Regret")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8, frameon=True)

    fig.suptitle("Matched-Horizon (H_eff=200) Bandits: Stationary Cost vs Non-Stationary Adaptation (20 seeds, t-95% CI)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "nonstationary_bandits.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P01 V2 benchmark complete: {len(summary_rows)} rows written.")


if __name__ == "__main__":
    main()
