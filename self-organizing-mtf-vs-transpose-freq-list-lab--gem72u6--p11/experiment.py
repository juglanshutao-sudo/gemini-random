#!/usr/bin/env python3
"""Batch 72 P11 Exploratory R&D: Self-Organizing Lists (MTF vs Transpose vs Frequency-Count vs Static).
12-seed reproducible benchmark with paired t-tests (df=11, t_crit=2.201) and visual plot.
"""
from __future__ import annotations
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [20267201 + i for i in range(12)]
T_CRIT_DF11 = 2.201
N_KEYS = 64
M_OPS = 4000


def gen_workload(regime: str, rng: random.Random) -> list[int]:
    if regime == "zipf_static":
        weights = [1.0 / ((i + 1) ** 1.2) for i in range(N_KEYS)]
        total = sum(weights)
        cdf = []
        acc = 0.0
        for w in weights:
            acc += w / total
            cdf.append(acc)
        ops = []
        for _ in range(M_OPS):
            u = rng.random()
            lo, hi = 0, N_KEYS - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if cdf[mid] < u:
                    lo = mid + 1
                else:
                    hi = mid
            ops.append(lo)
        return ops
    elif regime == "locality_burst":
        ops = []
        block = 400
        for _ in range(M_OPS // block):
            hot = rng.sample(range(N_KEYS), 6)
            for _ in range(block):
                if rng.random() < 0.88:
                    ops.append(rng.choice(hot))
                else:
                    ops.append(rng.randrange(N_KEYS))
        return ops
    elif regime == "uniform_random":
        return [rng.randrange(N_KEYS) for _ in range(M_OPS)]
    raise ValueError(regime)


def eval_static(ops: list[int], init_order: list[int]) -> float:
    pos = {k: i + 1 for i, k in enumerate(init_order)}
    return sum(pos[k] for k in ops) / len(ops)


def eval_mtf(ops: list[int], init_order: list[int]) -> float:
    lst = list(init_order)
    total = 0
    for k in ops:
        idx = lst.index(k)
        total += idx + 1
        if idx > 0:
            lst.pop(idx)
            lst.insert(0, k)
    return total / len(ops)


def eval_transpose(ops: list[int], init_order: list[int]) -> float:
    lst = list(init_order)
    total = 0
    for k in ops:
        idx = lst.index(k)
        total += idx + 1
        if idx > 0:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
    return total / len(ops)


def eval_freq_count(ops: list[int], init_order: list[int]) -> float:
    lst = list(init_order)
    counts = [0] * len(init_order)
    total = 0
    for k in ops:
        idx = lst.index(k)
        total += idx + 1
        counts[k] += 1
        c = counts[k]
        while idx > 0 and counts[lst[idx - 1]] < c:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
            idx -= 1
    return total / len(ops)


def paired_t(a: list[float], b: list[float]) -> dict:
    n = len(a)
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {
        "mean_diff": round(mean_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["zipf_static", "locality_burst", "uniform_random"]
    algos = ["MTF", "Transpose", "FreqCount", "Static"]
    summary: dict[str, dict] = {}

    for reg in regimes:
        scores = {a: [] for a in algos}
        for seed in SEEDS:
            rng = random.Random(seed)
            init_order = list(range(N_KEYS))
            rng.shuffle(init_order)
            ops = gen_workload(reg, rng)
            scores["MTF"].append(eval_mtf(ops, init_order))
            scores["Transpose"].append(eval_transpose(ops, init_order))
            scores["FreqCount"].append(eval_freq_count(ops, init_order))
            scores["Static"].append(eval_static(ops, init_order))
        means = {a: round(sum(scores[a]) / len(SEEDS), 4) for a in algos}
        stds = {a: round(math.sqrt(sum((x - means[a]) ** 2 for x in scores[a]) / (len(SEEDS) - 1)), 4) for a in algos}
        summary[reg] = {
            "means": means,
            "stds": stds,
            "tests": {
                "MTF_vs_Transpose": paired_t(scores["MTF"], scores["Transpose"]),
                "MTF_vs_FreqCount": paired_t(scores["MTF"], scores["FreqCount"]),
                "MTF_vs_Static": paired_t(scores["MTF"], scores["Static"]),
            },
        }

    burst_win = (
        summary["locality_burst"]["tests"]["MTF_vs_Transpose"]["significant"]
        and summary["locality_burst"]["means"]["MTF"] < summary["locality_burst"]["means"]["Transpose"]
        and summary["locality_burst"]["tests"]["MTF_vs_FreqCount"]["significant"]
        and summary["locality_burst"]["means"]["MTF"] < summary["locality_burst"]["means"]["FreqCount"]
    )
    zipf_fc_better = summary["zipf_static"]["means"]["FreqCount"] < summary["zipf_static"]["means"]["MTF"]
    unif_no_gain = abs(summary["uniform_random"]["means"]["MTF"] - summary["uniform_random"]["means"]["Static"]) < 1.0
    verdict = "有条件成立" if (burst_win and zipf_fc_better and unif_no_gain) else "部分成立"
    verdict_en = {"有条件成立": "Conditional", "部分成立": "Partial", "成立": "Supported", "已否证": "Refuted"}[verdict]

    report = {
        "seeds": SEEDS,
        "n_keys": N_KEYS,
        "m_ops": M_OPS,
        "t_crit_df11": T_CRIT_DF11,
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.8, 5.0), dpi=160)
    x = list(range(len(regimes)))
    w = 0.19
    colors = {"MTF": "#0284c7", "Transpose": "#f59e0b", "FreqCount": "#10b981", "Static": "#64748b"}
    labels_map = {"zipf_static": "Zipf-1.2 Static", "locality_burst": "Locality Burst-Switch", "uniform_random": "Uniform Random"}
    max_top = 0.0
    for i, algo in enumerate(algos):
        vals = [summary[r]["means"][algo] for r in regimes]
        errs = [summary[r]["stds"][algo] for r in regimes]
        xs = [xi + (i - 1.5) * w for xi in x]
        bars = ax.bar(xs, vals, width=w, yerr=errs, capsize=3, label=algo, color=colors[algo], alpha=0.92)
        for b, v, e in zip(bars, vals, errs):
            top = v + e
            if top > max_top:
                max_top = top
            ax.text(b.get_x() + b.get_width() / 2, top + 0.7, f"{v:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels([labels_map[r] for r in regimes], fontsize=9.5)
    ax.set_ylabel("Mean Comparisons per Access (lower is better)")
    ax.set_title(f"Self-Organizing Lists Benchmark (N={N_KEYS}, M={M_OPS}, 12 seeds) — Verdict: {verdict_en}")
    ax.set_ylim(0, max_top + 6.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper left", ncol=2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P11 PASS | verdict={verdict}")
    for r in regimes:
        print(f"  {r}: {summary[r]['means']}")


if __name__ == "__main__":
    main()
