#!/usr/bin/env python3
"""
Exploratory Lab P12: Multi-Armed Bandits (Epsilon-Greedy vs UCB1 vs Thompson Sampling vs EXP3).
Evaluates cumulative expected regret across 12 fixed seeds on 10-arm Bernoulli bandits under:
(1) Stationary reward means and (2) Abrupt-Shift non-stationary reward means (flip at T/2).
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import sys
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [1201 + i * 23 for i in range(12)]
K_ARMS = 10
HORIZON = 3000


def run_eps_greedy(probs_schedule: np.ndarray, rng: np.random.Generator, eps: float = 0.1) -> float:
    T, K = probs_schedule.shape
    counts = np.zeros(K, dtype=np.int64)
    sums = np.zeros(K, dtype=np.float64)
    regret = 0.0
    for t in range(T):
        if t < K:
            a = t
        elif rng.random() < eps:
            a = int(rng.integers(K))
        else:
            a = int(np.argmax(sums / counts))
        p_a = probs_schedule[t, a]
        regret += float(probs_schedule[t].max() - p_a)
        r = 1.0 if rng.random() < p_a else 0.0
        counts[a] += 1
        sums[a] += r
    return regret


def run_ucb1(probs_schedule: np.ndarray, rng: np.random.Generator) -> float:
    T, K = probs_schedule.shape
    counts = np.zeros(K, dtype=np.int64)
    sums = np.zeros(K, dtype=np.float64)
    regret = 0.0
    for t in range(T):
        if t < K:
            a = t
        else:
            means = sums / counts
            bonus = np.sqrt(2.0 * math.log(t + 1) / counts)
            a = int(np.argmax(means + bonus))
        p_a = probs_schedule[t, a]
        regret += float(probs_schedule[t].max() - p_a)
        r = 1.0 if rng.random() < p_a else 0.0
        counts[a] += 1
        sums[a] += r
    return regret


def run_thompson(probs_schedule: np.ndarray, rng: np.random.Generator) -> float:
    T, K = probs_schedule.shape
    alpha = np.ones(K, dtype=np.float64)
    beta = np.ones(K, dtype=np.float64)
    regret = 0.0
    for t in range(T):
        samples = rng.beta(alpha, beta)
        a = int(np.argmax(samples))
        p_a = probs_schedule[t, a]
        regret += float(probs_schedule[t].max() - p_a)
        r = 1.0 if rng.random() < p_a else 0.0
        if r > 0.5:
            alpha[a] += 1.0
        else:
            beta[a] += 1.0
    return regret


def run_exp3(probs_schedule: np.ndarray, rng: np.random.Generator) -> float:
    T, K = probs_schedule.shape
    gamma = min(1.0, math.sqrt(K * math.log(K) / ((math.e - 1.0) * T)))
    log_w = np.zeros(K, dtype=np.float64)
    regret = 0.0
    for t in range(T):
        m = log_w.max()
        w = np.exp(log_w - m)
        w_sum = w.sum()
        p = (1.0 - gamma) * (w / w_sum) + gamma / K
        a = int(rng.choice(K, p=p))
        p_a = probs_schedule[t, a]
        regret += float(probs_schedule[t].max() - p_a)
        r = 1.0 if rng.random() < p_a else 0.0
        est_r = r / p[a]
        log_w[a] += (gamma / K) * est_r
    return regret


def make_schedule(seed: int, nonstationary: bool) -> np.ndarray:
    rng = np.random.default_rng(seed)
    p1 = rng.uniform(0.15, 0.85, size=K_ARMS)
    sched = np.tile(p1, (HORIZON, 1))
    if nonstationary:
        # Abrupt reversal at midpoint: previous worst becomes best
        p2 = 1.0 - p1
        sched[HORIZON // 2 :] = p2
    return sched


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {
        "Eps-Greedy": run_eps_greedy,
        "UCB1": run_ucb1,
        "Thompson": run_thompson,
        "EXP3": run_exp3,
    }
    gc.collect()
    raw = {"stationary": {a: [] for a in algos}, "abrupt_shift": {a: [] for a in algos}}

    for s in SEEDS:
        for wname, nonstat in (("stationary", False), ("abrupt_shift", True)):
            sched = make_schedule(s, nonstat)
            for idx, (aname, afn) in enumerate(algos.items()):
                reg = afn(sched, np.random.default_rng(s * 100 + idx))
                raw[wname][aname].append(reg)

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in raw:
        summary[wname] = {}
        for aname in algos:
            arr = np.array(raw[wname][aname], dtype=np.float64)
            summary[wname][aname] = {
                "regret_mean": round(float(arr.mean()), 2),
                "regret_std": round(float(arr.std(ddof=1)), 2),
            }

    ts_st = summary["stationary"]["Thompson"]["regret_mean"]
    ucb_st = summary["stationary"]["UCB1"]["regret_mean"]
    eps_st = summary["stationary"]["Eps-Greedy"]["regret_mean"]
    ts_ns = summary["abrupt_shift"]["Thompson"]["regret_mean"]
    min_ns = min(summary["abrupt_shift"][a]["regret_mean"] for a in algos)

    h1_ts_vs_ucb = (ucb_st - ts_st) / ucb_st >= 0.35
    h2_ts_vs_eps = (eps_st - ts_st) / eps_st >= 0.50
    h3_ts_best_nonstat = ts_ns <= min_ns

    checks = {
        "H1_thompson_beats_ucb1_by_35pct_stationary": h1_ts_vs_ucb,
        "H2_thompson_beats_epsgreedy_by_50pct_stationary": h2_ts_vs_eps,
        "H3_thompson_lowest_regret_abrupt_shift": h3_ts_best_nonstat,
        "stationary_ts_vs_ucb1_reduction_pct": round((ucb_st - ts_st) / ucb_st * 100.0, 2),
        "stationary_ts_vs_eps_reduction_pct": round((eps_st - ts_st) / eps_st * 100.0, 2),
    }

    if h1_ts_vs_ucb and h2_ts_vs_eps and h3_ts_best_nonstat:
        verdict, verdict_en = "成立", "Supported"
    elif h1_ts_vs_ucb or h2_ts_vs_eps or h3_ts_best_nonstat:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "10-Arm Bernoulli Bandits: Eps-Greedy vs UCB1 vs Thompson Sampling vs EXP3",
        "seeds": SEEDS,
        "parameters": {"k_arms": K_ARMS, "horizon": HORIZON},
        "hypothesis": "Thompson Sampling cuts stationary regret by >=35% vs UCB1 and >=50% vs Eps-Greedy, AND remains lowest-regret under Abrupt-Shift non-stationarity.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["Eps-Greedy", "UCB1", "Thompson", "EXP3"]
    colors = ["#ef4444", "#f59e0b", "#059669", "#0284c7"]

    for ax, (wkey, wtitle) in zip(axes, [("stationary", "Stationary 10-Arm Bandit (T=3000)"), ("abrupt_shift", "Abrupt-Shift Bandit (Flip at T=1500)")]):
        means = [summary[wkey][n]["regret_mean"] for n in names]
        stds = [summary[wkey][n]["regret_std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Cumulative Expected Regret (Lower is Better)", fontsize=9.5)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + max(means) * 0.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + max(means) * 0.03, f"{m:.0f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"Multi-Armed Bandit 12-Seed Benchmark (K={K_ARMS}, T={HORIZON}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    sched = np.tile(np.array([0.1, 0.9]), (300, 1))
    r_ts = run_thompson(sched, np.random.default_rng(7))
    assert 0.0 <= r_ts < 40.0
    print("[PASS] P12 bandit self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P12 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
