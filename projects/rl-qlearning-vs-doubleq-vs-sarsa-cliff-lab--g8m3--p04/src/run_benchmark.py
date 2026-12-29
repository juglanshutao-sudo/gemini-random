"""Run 20-seed Tabular RL overestimation & risk-sensitivity benchmark and plot results."""
from __future__ import annotations

import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from rl_agents import run_cliffwalk, run_maxbias

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def smooth(x: np.ndarray, w: int = 15) -> np.ndarray:
    kernel = np.ones(w) / w
    return np.convolve(x, kernel, mode="valid")


def run_all() -> dict:
    algos = ["Q-Learning", "Double-Q", "SARSA", "Expected-SARSA"]
    seeds = list(range(20))

    cliff_curves = {}
    cliff_summary = {}
    for a in algos:
        rets = []
        falls = []
        for s in seeds:
            res = run_cliffwalk(a, episodes=500, slip_prob=0.0, seed=s)
            rets.append(res["returns"])
            falls.append(res["total_falls"])
        arr = np.array(rets)
        cliff_curves[a] = arr
        cliff_summary[a] = {
            "last100_return_mean": float(np.mean(arr[:, -100:])),
            "last100_return_std": float(np.std(np.mean(arr[:, -100:], axis=1))),
            "total_falls_mean": float(np.mean(falls)),
        }

    bias_curves = {}
    bias_summary = {}
    for a in algos:
        lefts = []
        qests = []
        for s in seeds:
            res = run_maxbias(a, episodes=300, seed=s)
            lefts.append(res["left_choices"])
            qests.append(res["q_left_est"])
        l_arr = np.array(lefts)
        q_arr = np.array(qests)
        bias_curves[a] = (l_arr, q_arr)
        bias_summary[a] = {
            "first100_left_pct": float(np.mean(l_arr[:, :100]) * 100.0),
            "last100_left_pct": float(np.mean(l_arr[:, -100:]) * 100.0),
            "peak_overest_bias": float(np.max(np.mean(q_arr, axis=0)) - (-0.1)),
        }

    summary = {"seeds": len(seeds), "cliffwalk": cliff_summary, "maxbias": bias_summary}
    with open(os.path.join(RESULTS_DIR, "rl_metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_results(cliff_curves, bias_curves, cliff_summary)
    return summary


def plot_results(cliff_curves, bias_curves, cliff_summary) -> None:
    colors = {
        "Q-Learning": "#ef4444",
        "Double-Q": "#f59e0b",
        "SARSA": "#2563eb",
        "Expected-SARSA": "#10b981",
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: CliffWalk Online Return
    ax = axes[0]
    for a, arr in cliff_curves.items():
        mean = smooth(np.mean(arr, axis=0), 15)
        se = smooth(np.std(arr, axis=0) / np.sqrt(arr.shape[0]), 15)
        xs = np.arange(len(mean)) + 15
        ax.plot(xs, mean, label=a, color=colors[a], linewidth=1.9)
        ax.fill_between(xs, mean - 1.96 * se, mean + 1.96 * se, color=colors[a], alpha=0.14)
    ax.set_ylim(-110, -10)
    ax.set_title("CliffWalk (4x12, eps=0.1)\nOnline Episode Return (20-seed mean +/- 95% CI)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Episode")
    ax.set_ylabel("Smoothed Online Return")
    ax.grid(True, alpha=0.3)

    # Panel 2: Maximization-Bias MDP % Left Actions
    ax = axes[1]
    for a, (l_arr, _) in bias_curves.items():
        mean = smooth(np.mean(l_arr, axis=0) * 100.0, 11)
        xs = np.arange(len(mean)) + 11
        ax.plot(xs, mean, label=a, color=colors[a], linewidth=1.9)
    ax.axhline(5.0, color="#1f2937", linestyle="--", linewidth=1.2, label="Optimal eps-greedy (5%)")
    ax.set_ylim(0, 85)
    ax.set_title("Maximization-Bias MDP (Sutton & Barto 6.7)\n% Suboptimal Left Actions from State A", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Episode")
    ax.set_ylabel("% Left Actions (lower is better)")
    ax.grid(True, alpha=0.3)

    # Panel 3: Online Safety Trade-off (Cliff Falls vs Last-100 Return)
    ax = axes[2]
    names = list(colors.keys())
    x = np.arange(len(names))
    falls = [cliff_summary[n]["total_falls_mean"] for n in names]
    bars = ax.bar(x, falls, width=0.52, color=[colors[n] for n in names])
    for b, n in zip(bars, names):
        ret = cliff_summary[n]["last100_return_mean"]
        ax.annotate(f"{b.get_height():.0f} falls\n(ret {ret:.1f})", (b.get_x() + b.get_width() / 2, b.get_height()), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=8.0)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylim(0, max(falls) * 1.25)
    ax.set_ylabel("Mean Total Cliff Falls (500 eps)")
    ax.set_title("Risk-Sensitivity on CliffWalk\nTotal Cliff Falls & Final Online Return", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=True, fontsize=8.8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Tabular RL Control Lab: Q-Learning vs Double-Q vs SARSA vs Expected SARSA (20 Seeds)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "rl_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    summary = run_all()
    print("Saved P04 RL benchmark")
    for k, v in summary["cliffwalk"].items():
        print(f"  [CliffWalk] {k:14s} ret_last100={v['last100_return_mean']:.2f} falls={v['total_falls_mean']:.1f}")
    for k, v in summary["maxbias"].items():
        print(f"  [MaxBias]   {k:14s} left_first100={v['first100_left_pct']:.1f}% peak_bias={v['peak_overest_bias']:.3f}")
