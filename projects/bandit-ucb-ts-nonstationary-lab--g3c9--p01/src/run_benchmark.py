"""Run multi-seed non-stationary bandit benchmark and emit metrics + PNG."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bandits import (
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

POLICIES = [
    ("EpsGreedy", EpsilonGreedy, {"eps": 0.1}),
    ("UCB1", UCB1, {"c": 1.0}),
    ("D-UCB(0.993)", DiscountedUCB, {"gamma": 0.993, "xi": 0.5}),
    ("SW-UCB(240)", SlidingWindowUCB, {"tau": 240, "xi": 0.5}),
    ("TS", ThompsonSampling, {}),
    ("D-TS(0.993)", DiscountedTS, {"gamma": 0.993}),
]


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    envs = [AbruptShiftEnv(horizon=2400, n_arms=6), SinusoidalDriftEnv(horizon=2400, n_arms=6)]
    seeds = list(range(100, 120))  # 20 seeds

    summary_rows = []
    curves = {}
    for env in envs:
        curves[env.name] = {}
        for label, cls, kwargs in POLICIES:
            regrets = []
            opt_rates = []
            for s in seeds:
                r, o = run_trial(env, cls, kwargs, seed=s)
                regrets.append(r)
                opt_rates.append(o)
            reg_mat = np.vstack(regrets)
            opt_mat = np.vstack(opt_rates)
            mean_reg = reg_mat.mean(axis=0)
            ci95 = 1.96 * reg_mat.std(axis=0, ddof=1) / np.sqrt(len(seeds))
            curves[env.name][label] = (mean_reg, ci95, opt_mat.mean(axis=0))
            summary_rows.append({
                "env": env.name,
                "policy": label,
                "seeds": len(seeds),
                "horizon": env.horizon,
                "final_regret_mean": round(float(mean_reg[-1]), 2),
                "final_regret_ci95": round(float(ci95[-1]), 2),
                "opt_arm_rate_pct": round(float(opt_mat.mean() * 100.0), 2),
                "post_shift_opt_rate_pct": round(float(opt_mat[:, env.horizon // 3:].mean() * 100.0), 2),
            })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": summary_rows}, f, indent=2)

    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    colors = ["#7f8c8d", "#c0392b", "#2980b9", "#16a085", "#e67e22", "#8e44ad"]
    t_axis = np.arange(2400)
    for ax, env in zip(axes, envs):
        for (label, _, _), col in zip(POLICIES, colors):
            m, ci, _ = curves[env.name][label]
            ax.plot(t_axis, m, label=label, color=col, linewidth=2.0)
            ax.fill_between(t_axis, m - ci, m + ci, color=col, alpha=0.14)
        if env.name == "abrupt_shift":
            for bp in [800, 1600]:
                ax.axvline(bp, color="#333333", linestyle="--", linewidth=1.0, alpha=0.6)
            ax.set_title("Abrupt Piecewise-Stationary Shifts (20 seeds, 95% CI)")
        else:
            ax.set_title("Smooth Sinusoidal Reward Drift (20 seeds, 95% CI)")
        ax.set_xlabel("Time Step t")
        ax.set_ylabel("Cumulative Pseudo-Regret")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8.5, frameon=True)

    fig.suptitle("Non-Stationary Multi-Armed Bandits: Stationary vs Discounted / Sliding-Window Policies", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "nonstationary_bandits.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P01 benchmark complete: {len(summary_rows)} rows written.")


if __name__ == "__main__":
    main()
