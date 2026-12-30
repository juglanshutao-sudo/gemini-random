#!/usr/bin/env python3
"""
P13 Exploratory R&D Lab: Multi-Armed Bernoulli Bandits (T=2000, K=8)
Compares Epsilon-Greedy, UCB1, KL-UCB, and Thompson-Sampling on Well-Separated vs Tight-Gap regimes across 12 seeds (3201..3212).
"""
import argparse
import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3201, 3213))
T_CRIT_11 = 2.201
HORIZON = 2000
N_TRIALS_PER_SEED = 10

REGIMES = {
    "well_separated": np.array([0.75, 0.55, 0.45, 0.40, 0.35, 0.30, 0.25, 0.20]),
    "tight_gap": np.array([0.55, 0.51, 0.49, 0.47, 0.44, 0.40, 0.35, 0.30]),
}


def kl_bernoulli(p: float, q: float) -> float:
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    q = min(max(q, 1e-12), 1.0 - 1e-12)
    return p * math.log(p / q) + (1.0 - p) * math.log((1.0 - p) / (1.0 - q))


def kl_ucb_index(p_hat: float, n_pulls: int, rhs: float) -> float:
    if p_hat >= 1.0 - 1e-12:
        return 1.0
    lo, hi = p_hat, 1.0 - 1e-12
    target = rhs / n_pulls
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if kl_bernoulli(p_hat, mid) <= target:
            lo = mid
        else:
            hi = mid
    return lo


def run_policy(policy: str, probs: np.ndarray, horizon: int, rng: np.random.Generator, reward_tape: np.ndarray = None) -> tuple[float, float]:
    k = len(probs)
    p_star = float(np.max(probs))
    opt_arm = int(np.argmax(probs))
    counts = np.zeros(k, dtype=int)
    sums = np.zeros(k, dtype=float)
    regret = 0.0
    opt_pulls = 0

    for t in range(1, horizon + 1):
        if policy == "Epsilon-Greedy":
            eps = 0.08
            if t <= k:
                arm = t - 1
            elif rng.random() < eps:
                arm = int(rng.integers(0, k))
            else:
                arm = int(np.argmax(sums / np.maximum(counts, 1)))
        elif policy == "UCB1":
            if t <= k:
                arm = t - 1
            else:
                means = sums / counts
                ucb = means + np.sqrt(2.0 * math.log(t) / counts)
                arm = int(np.argmax(ucb))
        elif policy == "KL-UCB":
            if t <= k:
                arm = t - 1
            else:
                rhs = math.log(t) + 3.0 * math.log(max(math.log(t), 1.0001))
                scores = [kl_ucb_index(sums[i] / counts[i], int(counts[i]), rhs) for i in range(k)]
                arm = int(np.argmax(scores))
        elif policy == "Thompson-Sampling":
            samples = rng.beta(1.0 + sums, 1.0 + (counts - sums))
            arm = int(np.argmax(samples))
        else:
            raise ValueError(policy)

        reward = float(reward_tape[t - 1, arm]) if reward_tape is not None else (1.0 if rng.random() < probs[arm] else 0.0)
        counts[arm] += 1
        sums[arm] += reward
        regret += p_star - float(probs[arm])
        if arm == opt_arm:
            opt_pulls += 1

    return regret, opt_pulls / horizon


def paired_t_test(a: list, b: list) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 4),
        "sd_diff": round(sd_d, 4),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(diff < 0.0)),
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    policies = ["Epsilon-Greedy", "UCB1", "KL-UCB", "Thompson-Sampling"]
    raw = {r: {p: {"regret": [], "opt_frac": []} for p in policies} for r in REGIMES}

    for r_name, probs in REGIMES.items():
        for seed in SEEDS:
            # Common Random Numbers (CRN): shared reward tape per (regime, seed, trial)
            tape_rng = np.random.default_rng(seed * 1000 + (1 if r_name == "well_separated" else 2))
            tapes = [(tape_rng.random((HORIZON, len(probs))) < probs[None, :]).astype(float) for _ in range(N_TRIALS_PER_SEED)]
            for p_idx, policy in enumerate(policies):
                pol_rng = np.random.default_rng(seed * 100 + p_idx * 10 + (1 if r_name == "well_separated" else 2))
                regs, opts = [], []
                for trial_idx in range(N_TRIALS_PER_SEED):
                    reg, opt = run_policy(policy, probs, HORIZON, pol_rng, reward_tape=tapes[trial_idx])
                    regs.append(reg)
                    opts.append(opt)
                raw[r_name][policy]["regret"].append(float(np.mean(regs)))
                raw[r_name][policy]["opt_frac"].append(float(np.mean(opts)))

    summary = {}
    for r_name in REGIMES:
        summary[r_name] = {}
        for policy in policies:
            rg = raw[r_name][policy]["regret"]
            op = raw[r_name][policy]["opt_frac"]
            summary[r_name][policy] = {
                "regret_mean": round(float(np.mean(rg)), 2),
                "regret_sd": round(float(np.std(rg, ddof=1)), 2),
                "opt_frac_mean": round(float(np.mean(op)), 4),
            }

    tests = {
        "well_ts_vs_ucb1": paired_t_test(raw["well_separated"]["Thompson-Sampling"]["regret"], raw["well_separated"]["UCB1"]["regret"]),
        "well_kl_vs_ucb1": paired_t_test(raw["well_separated"]["KL-UCB"]["regret"], raw["well_separated"]["UCB1"]["regret"]),
        "tight_ts_vs_ucb1": paired_t_test(raw["tight_gap"]["Thompson-Sampling"]["regret"], raw["tight_gap"]["UCB1"]["regret"]),
        "tight_kl_vs_ucb1": paired_t_test(raw["tight_gap"]["KL-UCB"]["regret"], raw["tight_gap"]["UCB1"]["regret"]),
        "tight_ts_vs_eg": paired_t_test(raw["tight_gap"]["Thompson-Sampling"]["regret"], raw["tight_gap"]["Epsilon-Greedy"]["regret"]),
        "tight_kl_vs_eg": paired_t_test(raw["tight_gap"]["KL-UCB"]["regret"], raw["tight_gap"]["Epsilon-Greedy"]["regret"]),
    }

    c1 = tests["well_ts_vs_ucb1"]["significant"] and tests["well_ts_vs_ucb1"]["mean_diff"] < 0
    c2 = tests["well_kl_vs_ucb1"]["significant"] and tests["well_kl_vs_ucb1"]["mean_diff"] < 0
    c3 = tests["tight_ts_vs_ucb1"]["significant"] and tests["tight_ts_vs_ucb1"]["mean_diff"] < 0
    c4 = tests["tight_kl_vs_ucb1"]["significant"] and tests["tight_kl_vs_ucb1"]["mean_diff"] < 0
    c5 = tests["tight_ts_vs_eg"]["significant"] and tests["tight_ts_vs_eg"]["mean_diff"] < 0
    c6 = tests["tight_kl_vs_eg"]["significant"] and tests["tight_kl_vs_eg"]["mean_diff"] < 0

    if all([c1, c2, c3, c4, c5, c6]):
        verdict, verdict_en = "成立", "Supported"
    elif (c1 and c2) and not (c3 and c4 and c5 and c6):
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    elif any([c1, c2, c3, c4]):
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "bandit-ucb1-thompson-klucb-lab--gem32a9--p13",
        "seeds": SEEDS,
        "horizon": HORIZON,
        "trials_per_seed": N_TRIALS_PER_SEED,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_well_ts_beats_ucb1": c1,
            "c2_well_kl_beats_ucb1": c2,
            "c3_tight_ts_beats_ucb1": c3,
            "c4_tight_kl_beats_ucb1": c4,
            "c5_tight_ts_beats_eg": c5,
            "c6_tight_kl_beats_eg": c6,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    policies = ["Epsilon-Greedy", "UCB1", "KL-UCB", "Thompson-Sampling"]
    short_labels = ["Eps-\nGreedy", "UCB1", "KL-UCB", "Thompson"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    panels = [
        ("well_separated", "Well-Separated Arms (p*=0.75, gap=0.20)"),
        ("tight_gap", "Tight-Gap Arms (p*=0.55, gap=0.04)"),
    ]

    for ax, (r_name, title) in zip(axes, panels):
        means = np.array([res["summary"][r_name][p]["regret_mean"] for p in policies])
        sds = np.array([res["summary"][r_name][p]["regret_sd"] for p in policies])
        lower = np.minimum(means, sds)
        x = np.arange(len(policies))
        bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        top_y = float(np.max(means + sds))
        ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        ax.set_ylabel("Cumulative Regret at T=2000 (lower=better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val = means[idx]
            sd = sds[idx]
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + sd + top_y * 0.03,
                f"{val:.1f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    fig.suptitle(
        f"P13 Multi-Armed Bandits (T=2000, K=8, 12 Seeds x 10 Trials) | Verdict: {res['verdict_en']}",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    # KL divergence identity & monotonicity
    assert abs(kl_bernoulli(0.5, 0.5)) < 1e-12
    assert kl_bernoulli(0.3, 0.7) > 0.3
    idx = kl_ucb_index(0.5, 10, math.log(100))
    assert 0.5 < idx < 1.0
    # Trivial 2-arm bandit: optimal arm must be pulled >75% of the time by TS and KL-UCB
    rng = np.random.default_rng(123)
    for pol in ["KL-UCB", "Thompson-Sampling"]:
        reg, opt = run_policy(pol, np.array([0.9, 0.1]), 400, rng)
        assert opt > 0.80 and reg < 60.0, f"{pol} failed trivial bandit: opt={opt}, reg={reg}"
    print("P13 self-test: 3/3 PASSED")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res = run_benchmark()
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(out_dir, "benchmark_plot.png"))
    print(json.dumps({"verdict": res["verdict"], "criteria": res["criteria"], "paired_t_tests": res["paired_t_tests"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
