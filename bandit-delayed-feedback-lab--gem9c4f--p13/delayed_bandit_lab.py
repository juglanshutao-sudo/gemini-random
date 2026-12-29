#!/usr/bin/env python3
"""
P13 Exploratory R&D: Multi-Armed Bandits under Delayed Feedback (delay = 0, 25, 80 rounds).
V3 Methodological Upgrade: Retain textbook UCB1 (c=sqrt(2)) AND add variance-calibrated UCB_Tuned (c=0.5)
alongside Thompson Sampling and Epsilon-Greedy (0.10) across 16 CRN seeds.
Refutable Hypotheses (16 seeds, 10 Bernoulli arms, T=2000 rounds, CRN reward matrix across policies):
- H1: At delay=80, Thompson Sampling achieves >= 20% lower cumulative regret than deterministic UCB1
      because randomized posterior sampling avoids batching identical suboptimal pulls while feedback is in flight.
- H2: Both UCB1 and Thompson Sampling still outperform Epsilon-Greedy (eps=0.10) by >= 25% at delay=0,
      while UCB1's regret multiplier from delay=0 to delay=80 exceeds 1.5x.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def simulate_bandit(algo: str, rewards_mat: np.ndarray, means: np.ndarray, delay: int, rng: np.random.Generator) -> float:
    t_max, k = rewards_mat.shape
    best_mean = float(np.max(means))
    counts = np.zeros(k, dtype=int)
    sums = np.zeros(k, dtype=float)
    alpha = np.ones(k, dtype=float)
    beta = np.ones(k, dtype=float)
    pending: dict[int, list[tuple[int, float]]] = {}
    regret = 0.0

    for t in range(t_max):
        if t in pending:
            for a, r in pending.pop(t):
                counts[a] += 1
                sums[a] += r
                if r > 0.5:
                    alpha[a] += 1.0
                else:
                    beta[a] += 1.0

        obs_total = int(np.sum(counts))
        if algo in ("UCB1", "UCB_Tuned"):
            unseen = np.where(counts == 0)[0]
            if len(unseen) > 0:
                arm = int(unseen[t % len(unseen)])
            else:
                coeff = 2.0 if algo == "UCB1" else 0.5
                ucb = (sums / counts) + np.sqrt(coeff * math.log(max(2, obs_total + 1)) / counts)
                arm = int(np.argmax(ucb))
        elif algo == "Thompson":
            samples = rng.beta(alpha, beta)
            arm = int(np.argmax(samples))
        else:  # EpsGreedy_01
            if rng.random() < 0.10 or obs_total == 0:
                arm = int(rng.integers(0, k))
            else:
                est = np.divide(sums, np.maximum(counts, 1))
                arm = int(np.argmax(est))

        r = float(rewards_mat[t, arm])
        regret += best_mean - float(means[arm])
        arr_t = t + delay
        if delay == 0:
            counts[arm] += 1
            sums[arm] += r
            if r > 0.5:
                alpha[arm] += 1.0
            else:
                beta[arm] += 1.0
        else:
            pending.setdefault(arr_t, []).append((arm, r))
    return float(regret)


def run_experiment(seeds: int = 16, t_max: int = 2000, out_dir: Path | None = None) -> dict:
    algos = ["UCB1", "UCB_Tuned", "Thompson", "EpsGreedy_01"]
    delays = [0, 25, 80]
    store = {f"d{d}": {a: [] for a in algos} for d in delays}

    for s in range(seeds):
        rng_env = np.random.default_rng(13000 + s)
        means = np.array([0.22, 0.28, 0.34, 0.38, 0.42, 0.46, 0.50, 0.54, 0.59, 0.68])
        rng_env.shuffle(means)
        rewards_mat = (rng_env.random((t_max, len(means))) < means[None, :]).astype(float)
        for d in delays:
            for a_idx, a in enumerate(algos):
                reg = simulate_bandit(a, rewards_mat, means, d, np.random.default_rng(50000 + s * 100 + d * 10 + a_idx))
                store[f"d{d}"][a].append(reg)

    summary = {}
    for d in delays:
        dk = f"d{d}"
        summary[dk] = {}
        for a in algos:
            summary[dk][a] = {
                "mean_regret": round(float(np.mean(store[dk][a])), 2),
                "std_regret": round(float(np.std(store[dk][a], ddof=1)), 2),
            }

    u0, u80 = summary["d0"]["UCB1"]["mean_regret"], summary["d80"]["UCB1"]["mean_regret"]
    ut0, ut80 = summary["d0"]["UCB_Tuned"]["mean_regret"], summary["d80"]["UCB_Tuned"]["mean_regret"]
    ts0, ts80 = summary["d0"]["Thompson"]["mean_regret"], summary["d80"]["Thompson"]["mean_regret"]
    eg0 = summary["d0"]["EpsGreedy_01"]["mean_regret"]
    res = {
        "seeds": seeds,
        "horizon_T": t_max,
        "n_arms": 10,
        "summary": summary,
        "derived_metrics": {
            "h1_ts_regret_cut_pct_vs_ucb1_at_d80": round((u80 - ts80) / max(u80, 1e-9) * 100.0, 2),
            "h1_ts_regret_cut_pct_vs_ucb_tuned_at_d80": round((ut80 - ts80) / max(ut80, 1e-9) * 100.0, 2),
            "h2_ucb1_cut_pct_vs_eg_at_d0": round((eg0 - u0) / max(eg0, 1e-9) * 100.0, 2),
            "h2_ucb_tuned_cut_pct_vs_eg_at_d0": round((eg0 - ut0) / max(eg0, 1e-9) * 100.0, 2),
            "h2_ts_cut_pct_vs_eg_at_d0": round((eg0 - ts0) / max(eg0, 1e-9) * 100.0, 2),
            "h2_ucb1_delay80_over_delay0_ratio": round(u80 / max(u0, 1e-9), 2),
            "h2_ucb_tuned_delay80_over_delay0_ratio": round(ut80 / max(ut0, 1e-9), 2),
            "h2_ts_delay80_over_delay0_ratio": round(ts80 / max(ts0, 1e-9), 2),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=150)
        xs = np.arange(len(delays))
        w = 0.19
        colors = {"UCB1": "#2e86c1", "UCB_Tuned": "#8e44ad", "Thompson": "#28b463", "EpsGreedy_01": "#e75a4b"}
        names = {"UCB1": "UCB1 (c=sqrt(2))", "UCB_Tuned": "UCB Tuned (c=0.5)", "Thompson": "Thompson Sampling", "EpsGreedy_01": "Epsilon-Greedy (0.10)"}
        offsets = [-1.5, -0.5, 0.5, 1.5]
        for idx, a in enumerate(algos):
            ms = [summary[f"d{d}"][a]["mean_regret"] for d in delays]
            ss = [summary[f"d{d}"][a]["std_regret"] for d in delays]
            bars = ax.bar(xs + offsets[idx] * w, ms, yerr=ss, width=w, capsize=3.5, color=colors[a], label=names[a])
            for bar, mv, sv in zip(bars, ms, ss):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + 4.0, f"{mv:.0f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
        ax.set_xticks(xs)
        ax.set_xticklabels(["Delay = 0\n(Immediate)", "Delay = 25\n(Moderate)", "Delay = 80\n(Severe)"], fontsize=10)
        ax.set_ylabel("Cumulative Regret at T=2000 (Lower = Better)")
        ax.set_ylim(0, max(summary[f"d{d}"][a]["mean_regret"] + summary[f"d{d}"][a]["std_regret"] for d in delays for a in algos) * 1.24)
        ax.set_title(f"P13 Multi-Armed Bandits under Delayed Feedback ({seeds} Seeds, T=2000)", fontsize=12, fontweight="bold")
        ax.grid(axis="y", alpha=0.25)
        ax.legend(loc="upper left", fontsize=8.8, ncol=2)
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(1)
    means = np.array([0.2, 0.5, 0.8])
    rm = (rng.random((300, 3)) < means[None, :]).astype(float)
    r_ts = simulate_bandit("Thompson", rm, means, 0, np.random.default_rng(2))
    r_ut = simulate_bandit("UCB_Tuned", rm, means, 0, np.random.default_rng(2))
    assert 0.0 <= r_ts < 60.0 and 0.0 <= r_ut < 80.0
    print(f"delayed_bandit_lab self-test: PASS (ts={r_ts:.2f}, ucb_tuned={r_ut:.2f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=16)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    print(json.dumps(run_experiment(args.seeds, out_dir=Path(__file__).resolve().parent), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
