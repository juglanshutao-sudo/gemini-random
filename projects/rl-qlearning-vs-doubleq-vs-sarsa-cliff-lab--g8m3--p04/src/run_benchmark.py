"""Run V2 20-seed Tabular RL benchmark (Deterministic + Slippery CliffWalk, Greedy Eval, MaxBias)."""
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


def smooth_mean_and_se(arr: np.ndarray, w: int = 15) -> tuple[np.ndarray, np.ndarray]:
    """Compute mean and exact SE AFTER smoothing each seed independently (fixes CI inflation)."""
    sm = np.array([smooth(row, w) for row in arr])
    mean = np.mean(sm, axis=0)
    se = np.std(sm, axis=0, ddof=1) / np.sqrt(sm.shape[0])
    return mean, se


def run_all() -> dict:
    algos = ["Q-Learning", "Double-Q", "SARSA", "Expected-SARSA"]
    seeds = list(range(20))

    cliff_det_curves, cliff_det_summary = {}, {}
    cliff_slip_summary = {}
    for a in algos:
        rets, falls, grets = [], [], []
        for s in seeds:
            res = run_cliffwalk(a, episodes=500, slip_prob=0.0, seed=s)
            rets.append(res["returns"])
            falls.append(res["total_falls"])
            grets.append(res["greedy_return"])
        arr = np.array(rets)
        cliff_det_curves[a] = arr
        cliff_det_summary[a] = {
            "last100_online_mean": float(np.mean(arr[:, -100:])),
            "last100_online_std": float(np.std(np.mean(arr[:, -100:], axis=1), ddof=1)),
            "greedy_eval_mean": float(np.mean(grets)),
            "total_falls_mean": float(np.mean(falls)),
            "total_falls_std": float(np.std(falls, ddof=1)),
        }
        # Stochastic slippery CliffWalk (slip_prob=0.1)
        s_rets, s_grets = [], []
        for s in seeds:
            res_s = run_cliffwalk(a, episodes=500, slip_prob=0.1, seed=s)
            s_rets.append(res_s["returns"])
            s_grets.append(res_s["greedy_return"])
        s_arr = np.array(s_rets)
        cliff_slip_summary[a] = {
            "last100_online_mean": float(np.mean(s_arr[:, -100:])),
            "greedy_eval_mean": float(np.mean(s_grets)),
        }

    bias_curves, bias_summary = {}, {}
    for a in algos:
        lefts, qests = [], []
        for s in seeds:
            res = run_maxbias(a, episodes=300, seed=s)
            lefts.append(res["left_choices"])
            qests.append(res["q_left_est"])
        l_arr = np.array(lefts)
        q_arr = np.array(qests)
        bias_curves[a] = (l_arr, q_arr)
        # Measure learned peak overestimation over episodes 15..300 (excluding zero-init floor)
        post_mean_q = np.mean(q_arr[:, 15:], axis=0)
        bias_summary[a] = {
            "first100_left_pct": float(np.mean(l_arr[:, :100]) * 100.0),
            "first100_left_std": float(np.std(np.mean(l_arr[:, :100], axis=1) * 100.0, ddof=1)),
            "last100_left_pct": float(np.mean(l_arr[:, -100:]) * 100.0),
            "post_init_peak_q_left": float(np.max(post_mean_q)),
        }

    summary = {
        "seeds": len(seeds),
        "hyperparams": {"alpha": 0.1, "gamma": 1.0, "eps": 0.1},
        "cliffwalk_det": cliff_det_summary,
        "cliffwalk_slip01": cliff_slip_summary,
        "maxbias": bias_summary,
    }
    with open(os.path.join(RESULTS_DIR, "rl_metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_results(cliff_det_curves, bias_curves, cliff_det_summary, cliff_slip_summary)
    return summary


def plot_results(cliff_curves, bias_curves, cliff_det_summary, cliff_slip_summary) -> None:
    colors = {
        "Q-Learning": "#ef4444",
        "Double-Q": "#f59e0b",
        "SARSA": "#2563eb",
        "Expected-SARSA": "#10b981",
    }
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 4.9), dpi=160)

    # Panel 1: Deterministic CliffWalk Online Return (exact smoothed-seed 95% CI)
    ax = axes[0]
    for a, arr in cliff_curves.items():
        mean, se = smooth_mean_and_se(arr, 15)
        xs = np.arange(len(mean)) + 15
        ax.plot(xs, mean, label=a, color=colors[a], linewidth=1.9)
        ax.fill_between(xs, mean - 1.96 * se, mean + 1.96 * se, color=colors[a], alpha=0.16)
    ax.set_ylim(-115, -10)
    ax.set_title("CliffWalk (4x12, slip=0, alpha=0.1, eps=0.1)\nOnline Return (20-seed smoothed 95% CI)", fontsize=10.0, fontweight="bold")
    ax.set_xlabel("Episode")
    ax.set_ylabel("Smoothed Online Return")
    ax.grid(True, alpha=0.3)

    # Panel 2: Maximization-Bias MDP % Left Actions with 95% CI & unclipped ylim(0, 100)
    ax = axes[1]
    for a, (l_arr, _) in bias_curves.items():
        mean, se = smooth_mean_and_se(l_arr * 100.0, 11)
        xs = np.arange(len(mean)) + 11
        ax.plot(xs, mean, label=a, color=colors[a], linewidth=1.9)
        ax.fill_between(xs, np.clip(mean - 1.96 * se, 0, 100), np.clip(mean + 1.96 * se, 0, 100), color=colors[a], alpha=0.14)
    ax.axhline(5.0, color="#1f2937", linestyle="--", linewidth=1.2, label="Optimal eps-greedy (5%)")
    ax.set_ylim(0, 100)
    ax.set_title("Maximization-Bias MDP (Sutton & Barto 6.7)\n% Suboptimal Left Actions (mean +/- 95% CI)", fontsize=10.0, fontweight="bold")
    ax.set_xlabel("Episode")
    ax.set_ylabel("% Left Actions (lower is better)")
    ax.grid(True, alpha=0.3)

    # Panel 3: Online (slip=0) vs Greedy Eval vs Slippery (slip=0.1) Return
    ax = axes[2]
    names = list(colors.keys())
    x = np.arange(len(names))
    w = 0.26
    v_on = [cliff_det_summary[n]["last100_online_mean"] for n in names]
    v_gr = [cliff_det_summary[n]["greedy_eval_mean"] for n in names]
    v_sl = [cliff_slip_summary[n]["last100_online_mean"] for n in names]
    ax.bar(x - w, v_on, w, label="Online (slip=0)", color="#3b82f6")
    ax.bar(x, v_gr, w, label="Greedy Eval (slip=0)", color="#10b981")
    ax.bar(x + w, v_sl, w, label="Online (slip=0.1)", color="#f97316")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Mean Episode Return (higher is better)")
    ax.set_title("Online Safety vs Greedy Optimality\n& Stochastic Slip (slip=0.1)", fontsize=10.0, fontweight="bold")
    ax.legend(fontsize=7.8, loc="lower right")
    ax.grid(True, axis="y", alpha=0.25)

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=True, fontsize=8.8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Tabular RL Control Lab: Q-Learning vs Double-Q vs SARSA vs Expected SARSA (20 Seeds)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "rl_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    summary = run_all()
    print("Saved P04 V2 RL benchmark")
    for k, v in summary["cliffwalk_det"].items():
        sl = summary["cliffwalk_slip01"][k]["last100_online_mean"]
        print(f"  [Cliff] {k:14s} online0={v['last100_online_mean']:.2f} greedy0={v['greedy_eval_mean']:.1f} online_slip01={sl:.2f} falls={v['total_falls_mean']:.1f}")
    for k, v in summary["maxbias"].items():
        print(f"  [Bias]  {k:14s} left_first100={v['first100_left_pct']:.1f}% post_init_peak_Q={v['post_init_peak_q_left']:.3f}")
