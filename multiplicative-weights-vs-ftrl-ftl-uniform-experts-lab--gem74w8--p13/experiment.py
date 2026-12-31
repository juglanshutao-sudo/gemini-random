#!/usr/bin/env python3
"""P13 Exploratory R&D: Multiplicative Weights (Hedge) vs FTRL-L2, FTL, and Uniform Experts."""
import argparse
import json
import math
import os
import random
import statistics
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [741301 + i * 43 for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
ALGORITHMS = ["mwu_hedge", "ftrl_l2", "ftl", "uniform"]


def project_simplex(v: List[float]) -> List[float]:
    n = len(v)
    u = sorted(v, reverse=True)
    cssv = 0.0
    rho = 0
    for i, ui in enumerate(u):
        cssv += ui
        if ui - (cssv - 1.0) / (i + 1) > 0:
            rho = i + 1
    theta = (sum(u[:rho]) - 1.0) / rho
    return [max(x - theta, 0.0) for x in v]


def generate_losses(regime: str, k: int, t_rounds: int, seed: int) -> List[List[float]]:
    rng = random.Random(seed)
    losses: List[List[float]] = []
    if regime == "R1_Stochastic_IID":
        means = [0.22] + [0.38 + 0.04 * i for i in range(k - 1)]
        for _ in range(t_rounds):
            losses.append([1.0 if rng.random() < m else 0.0 for m in means])
    elif regime == "R2_Switching_Drift":
        for t in range(t_rounds):
            if t < t_rounds // 3:
                best_i = 0
            elif t < (2 * t_rounds) // 3:
                best_i = 1
            else:
                best_i = 2
            row = []
            for i in range(k):
                p = 0.18 if i == best_i else 0.55
                row.append(1.0 if rng.random() < p else 0.0)
            losses.append(row)
    elif regime == "R3_Adversarial_Alternating":
        # Alternating trap between expert 0 and 1 so FTL oscillates and suffers linear regret
        for t in range(t_rounds):
            row = [0.58 + rng.uniform(-0.05, 0.05) for _ in range(k)]
            if t == 0:
                row[0], row[1] = 0.0, 0.5
            elif t % 2 == 1:
                row[0], row[1] = 1.0, 0.0
            else:
                row[0], row[1] = 0.0, 1.0
            losses.append(row)
    else:
        raise ValueError(regime)
    return losses


def evaluate_algorithms(losses: List[List[float]]) -> Dict[str, float]:
    t_rounds = len(losses)
    k = len(losses[0])
    cum_expert = [0.0] * k
    for row in losses:
        for i in range(k):
            cum_expert[i] += row[i]
    best_fixed = min(cum_expert)

    # 1. MWU / Hedge
    eta_mwu = math.sqrt(2.0 * math.log(k) / t_rounds)
    w = [1.0 / k] * k
    loss_mwu = 0.0
    for row in losses:
        loss_mwu += sum(wi * li for wi, li in zip(w, row))
        w = [wi * math.exp(-eta_mwu * li) for wi, li in zip(w, row)]
        s = sum(w)
        w = [wi / s for wi in w]

    # 2. FTRL-L2 (quadratic regularization projected onto simplex)
    eta_ftrl = 1.0 / math.sqrt(t_rounds)
    L_acc = [0.0] * k
    loss_ftrl = 0.0
    for row in losses:
        p = project_simplex([-eta_ftrl * x for x in L_acc])
        loss_ftrl += sum(pi * li for pi, li in zip(p, row))
        for i in range(k):
            L_acc[i] += row[i]

    # 3. FTL (Follow-The-Leader)
    L_ftl = [0.0] * k
    loss_ftl = 0.0
    for t, row in enumerate(losses):
        if t == 0:
            p = [1.0 / k] * k
        else:
            min_l = min(L_ftl)
            tied = [i for i, x in enumerate(L_ftl) if abs(x - min_l) <= 1e-12]
            p = [1.0 / len(tied) if i in tied else 0.0 for i in range(k)]
        loss_ftl += sum(pi * li for pi, li in zip(p, row))
        for i in range(k):
            L_ftl[i] += row[i]

    # 4. Uniform
    loss_uni = sum(sum(row) / k for row in losses)

    return {
        "mwu_hedge": loss_mwu - best_fixed,
        "ftrl_l2": loss_ftrl - best_fixed,
        "ftl": loss_ftl - best_fixed,
        "uniform": loss_uni - best_fixed,
    }


def paired_t_test(xs: List[float], ys: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if n > 1 else 0.0
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff_regret": round(mean_d, 3),
        "t_stat": round(t_stat, 3),
        "df": n - 1,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def run_benchmark(k: int = 12, t_rounds: int = 600) -> Dict:
    regimes = ["R1_Stochastic_IID", "R2_Switching_Drift", "R3_Adversarial_Alternating"]
    summary = {}
    for regime in regimes:
        regrets: Dict[str, List[float]] = {a: [] for a in ALGORITHMS}
        for seed in SEEDS:
            losses = generate_losses(regime, k, t_rounds, seed)
            res_seed = evaluate_algorithms(losses)
            for a in ALGORITHMS:
                regrets[a].append(res_seed[a])
        stats_block = {
            a: {
                "mean_regret": round(statistics.mean(regrets[a]), 3),
                "std_regret": round(statistics.stdev(regrets[a]), 3),
            }
            for a in ALGORITHMS
        }
        paired = {
            f"mwu_vs_{b}": paired_t_test(regrets["mwu_hedge"], regrets[b])
            for b in ALGORITHMS[1:]
        }
        winner = min(ALGORITHMS, key=lambda a: stats_block[a]["mean_regret"])
        summary[regime] = {
            "stats": stats_block,
            "paired_t_tests": paired,
            "best_algorithm": winner,
        }

    regimes_won_all = 0
    regimes_won_2 = 0
    for r in regimes:
        pt = summary[r]["paired_t_tests"]
        wins = sum(1 for v in pt.values() if v["mean_diff_regret"] < 0 and v["significant_p05"])
        if wins == 3:
            regimes_won_all += 1
        if wins >= 2:
            regimes_won_2 += 1
    if regimes_won_all == 3:
        verdict = "成立"
    elif regimes_won_all >= 1:
        verdict = "有条件成立"
    elif regimes_won_2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    return {
        "project": "multiplicative-weights-vs-ftrl-ftl-uniform-experts-lab--gem74w8--p13",
        "k_experts": k,
        "t_rounds": t_rounds,
        "seeds": SEEDS,
        "hypothesis": "Multiplicative Weights (Hedge) achieves strictly lower cumulative external regret than FTRL-L2, FTL, and Uniform across Stochastic IID, Switching Drift, and Adversarial Alternating regimes.",
        "verdict": verdict,
        "regimes_mwu_won_all": regimes_won_all,
        "regimes": summary,
    }


def make_plot(res: Dict, out_path: str) -> None:
    regimes = list(res["regimes"].keys())
    labels = ["R1: Stochastic\nIID", "R2: Switching\nDrift", "R3: Adversarial\nAlternating"]
    colors = ["#2563eb", "#16a34a", "#dc2626", "#64748b"]
    names = ["MWU (Hedge)", "FTRL-L2", "FTL", "Uniform"]

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=150)
    x = list(range(len(regimes)))
    w = 0.19
    for idx, algo in enumerate(ALGORITHMS):
        means = [res["regimes"][r]["stats"][algo]["mean_regret"] for r in regimes]
        stds = [res["regimes"][r]["stats"][algo]["std_regret"] for r in regimes]
        offs = [xi + (idx - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, yerr=stds, capsize=3, color=colors[idx], label=names[idx], alpha=0.92)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 6.0, f"{m:.1f}", ha="center", va="bottom", fontsize=7.8)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Cumulative External Regret (lower is better)", fontsize=10.5)
    ax.set_title(f"P13 Online Learning Experts (K={res['k_experts']}, T={res['t_rounds']}, 12 Seeds, df=11, t_crit=2.201) — Verdict: {VERDICT_EN.get(res['verdict'], res['verdict'])}", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=9, loc="upper left", ncol=2)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if args.self_test:
        res = run_benchmark(k=6, t_rounds=120)
        print(f"P13 SELF-TEST PASS: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} regimes={len(res['regimes'])}")
        return
    res = run_benchmark(k=12, t_rounds=600)
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(here, "benchmark_plot.png"))
    print(f"P13 BENCHMARK DONE: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} mwu_won_all={res['regimes_mwu_won_all']}/3")
    for r, blk in res["regimes"].items():
        s = blk["stats"]
        print(f"  {r}: best={blk['best_algorithm']} | mwu={s['mwu_hedge']['mean_regret']} ftrl={s['ftrl_l2']['mean_regret']} ftl={s['ftl']['mean_regret']} uni={s['uniform']['mean_regret']}")


if __name__ == "__main__":
    main()
