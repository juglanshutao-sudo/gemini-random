#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): Multi-Armed Bernoulli Bandit Cumulative Regret —
Thompson Sampling (Beta-Bernoulli) vs UCB1 vs KL-UCB vs Epsilon-Greedy (ε=0.1).

Preregistered Hypotheses:
- H1 (Standard 10-Arm Bernoulli Bandit, T=5,000, 12 seeds): Both Thompson Sampling and KL-UCB
  cut cumulative regret by >= 40% vs UCB1 and by >= 65% vs Epsilon-Greedy (ε=0.1).
- H2 (Hard Near-Tie Arms, p*=0.55 vs nine arms at 0.50, Δ=0.05, T=5,000): Thompson Sampling
  achieves >= 30% lower cumulative regret than UCB1 while maintaining >= 70% optimal-arm pull
  fraction during the final 1,000 steps.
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


def _kl_bern(p: float, q: float) -> float:
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    q = min(max(q, 1e-12), 1.0 - 1e-12)
    return p * math.log(p / q) + (1.0 - p) * math.log((1.0 - p) / (1.0 - q))


def _kl_ucb_upper(p_hat: float, bound: float) -> float:
    lo, hi = p_hat, 1.0 - 1e-12
    if bound <= 0.0:
        return p_hat
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if _kl_bern(p_hat, mid) <= bound:
            lo = mid
        else:
            hi = mid
    return lo


def run_bandit(
    probs: np.ndarray,
    T: int,
    algo: str,
    algo_rng: np.random.Generator,
    reward_u: np.ndarray,
) -> tuple[float, float]:
    """Run bandit using paired Common Random Numbers (`reward_u[t-1, arm] < probs[arm]`) across algorithms."""
    K = len(probs)
    best_p = float(np.max(probs))
    best_arm = int(np.argmax(probs))
    pulls = np.zeros(K, dtype=np.int64)
    wins = np.zeros(K, dtype=np.int64)
    regret = 0.0
    late_opt = 0

    for t in range(1, T + 1):
        if algo == "Thompson":
            samples = algo_rng.beta(wins + 1.0, (pulls - wins) + 1.0)
            arm = int(np.argmax(samples))
        elif algo == "UCB1":
            if t <= K:
                arm = t - 1
            else:
                means = wins / pulls
                bonus = np.sqrt(2.0 * math.log(t) / pulls)
                arm = int(np.argmax(means + bonus))
        elif algo == "KL_UCB":
            if t <= K:
                arm = t - 1
            else:
                rhs = math.log(t) + 3.0 * math.log(max(1.0001, math.log(t)))
                scores = [_kl_ucb_upper(float(wins[i]) / float(pulls[i]), rhs / float(pulls[i])) for i in range(K)]
                arm = int(np.argmax(scores))
        else:  # EpsGreedy_01
            if t <= K:
                arm = t - 1
            elif algo_rng.random() < 0.10:
                arm = int(algo_rng.integers(0, K))
            else:
                arm = int(np.argmax(wins / pulls))

        reward = 1 if reward_u[t - 1, arm] < probs[arm] else 0
        pulls[arm] += 1
        wins[arm] += reward
        regret += best_p - float(probs[arm])
        if t > T - 1000 and arm == best_arm:
            late_opt += 1

    return regret, late_opt / 1000.0 * 100.0


def run_experiment(n_seeds: int = 12) -> dict:
    T = 5000
    regimes = [
        ("standard_10arm", np.array([0.75, 0.60, 0.55, 0.50, 0.45, 0.40, 0.35, 0.30, 0.25, 0.20])),
        ("hard_neartie", np.array([0.55] + [0.50] * 9)),
    ]
    algos = ["Thompson", "KL_UCB", "UCB1", "EpsGreedy_01"]
    regrets = {r: {a: [] for a in algos} for r, _ in regimes}
    late_opts = {r: {a: [] for a in algos} for r, _ in regimes}

    for r_idx, (rname, probs) in enumerate(regimes):
        K = len(probs)
        for seed in range(n_seeds):
            # Common Random Numbers: paired reward realizations shared across all 4 algorithms per seed
            env_rng = np.random.default_rng(1512000 + r_idx * 1000 + seed)
            reward_u = env_rng.random((T, K))
            for idx, a in enumerate(algos):
                algo_rng = np.random.default_rng(1512500 + r_idx * 1000 + seed * 10 + idx)
                reg, lopt = run_bandit(probs, T, a, algo_rng, reward_u)
                regrets[rname][a].append(reg)
                late_opts[rname][a].append(lopt)

    summary: dict = {
        "config": {"n_seeds": n_seeds, "T": T, "K": 10, "paired_common_random_numbers": True},
        "regimes": {},
    }
    for rname, _ in regimes:
        summary["regimes"][rname] = {
            a: {
                "mean_regret": round(float(np.mean(regrets[rname][a])), 2),
                "std_regret": round(float(np.std(regrets[rname][a], ddof=1)), 2),
                "late_1000_opt_pull_pct": round(float(np.mean(late_opts[rname][a])), 2),
            }
            for a in algos
        }

    s1 = summary["regimes"]["standard_10arm"]
    s2 = summary["regimes"]["hard_neartie"]
    summary["derived"] = {
        "h1_ts_regret_cut_vs_ucb1_pct": round((1.0 - s1["Thompson"]["mean_regret"] / s1["UCB1"]["mean_regret"]) * 100.0, 2),
        "h1_klucb_regret_cut_vs_ucb1_pct": round((1.0 - s1["KL_UCB"]["mean_regret"] / s1["UCB1"]["mean_regret"]) * 100.0, 2),
        "h1_ts_regret_cut_vs_eps_pct": round((1.0 - s1["Thompson"]["mean_regret"] / s1["EpsGreedy_01"]["mean_regret"]) * 100.0, 2),
        "h1_klucb_regret_cut_vs_eps_pct": round((1.0 - s1["KL_UCB"]["mean_regret"] / s1["EpsGreedy_01"]["mean_regret"]) * 100.0, 2),
        "h2_hard_ts_regret_cut_vs_ucb1_pct": round((1.0 - s2["Thompson"]["mean_regret"] / s2["UCB1"]["mean_regret"]) * 100.0, 2),
        "h2_hard_ts_late_opt_pct": s2["Thompson"]["late_1000_opt_pull_pct"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    algos = [
        ("Thompson", "#16a34a", "Thompson\nSampling"),
        ("KL_UCB", "#2563eb", "KL-UCB"),
        ("UCB1", "#f59e0b", "UCB1"),
        ("EpsGreedy_01", "#dc2626", "ε-Greedy\n(ε=0.1)"),
    ]
    for ax, rname, title in [
        (ax1, "standard_10arm", "Standard 10-Arm Bandit (T = 5,000, CRN)"),
        (ax2, "hard_neartie", "Hard Near-Tie Arms (p*=0.55 vs 0.50, Δ=0.05)"),
    ]:
        ys = [summary["regimes"][rname][a]["mean_regret"] for a, _, _ in algos]
        es = [summary["regimes"][rname][a]["std_regret"] for a, _, _ in algos]
        bars = ax.bar([l for _, _, l in algos], ys, yerr=es, capsize=3, color=[c for _, c, _ in algos])
        mx = max(y + e for y, e in zip(ys, es))
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + mx * 0.03, f"{y:.1f}", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
        ax.set_ylim(0, mx * 1.25)
        ax.set_ylabel("Mean Cumulative Regret")
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Multi-Armed Bernoulli Bandits: Thompson vs KL-UCB vs UCB1 vs ε-Greedy (12 Paired Seeds)", fontsize=10.4, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    env_rng = np.random.default_rng(7)
    algo_rng = np.random.default_rng(8)
    reward_u = env_rng.random((1000, 3))
    reg_ts, opt_ts = run_bandit(np.array([0.8, 0.2, 0.2]), 1000, "Thompson", algo_rng, reward_u)
    assert reg_ts < 40 and opt_ts > 90
    print(f"bandit_regret_lab self-test: PASS (3-arm CRN TS regret={reg_ts:.1f}, late_opt={opt_ts:.1f}%)")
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
