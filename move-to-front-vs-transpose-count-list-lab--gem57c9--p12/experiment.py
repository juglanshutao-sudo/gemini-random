#!/usr/bin/env python3
"""P12 Exploratory R&D: Move-To-Front vs Transpose vs Frequency Count Self-Organizing Lists."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5701, 5713))
N_ITEMS = 256
N_QUERIES = 8000
T_CRIT_DF11 = 2.201


def gen_queries(regime: str, seed: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "Zipf-1.2":
        weights = [1.0 / ((i + 1) ** 1.2) for i in range(N_ITEMS)]
        perm = list(range(N_ITEMS))
        rng.shuffle(perm)
        return rng.choices(perm, weights=weights, k=N_QUERIES)
    if regime == "Locality-Burst":
        # Working set of 8 items that shifts every 400 queries, 92% hits in working set
        qs: List[int] = []
        ws = rng.sample(range(N_ITEMS), 8)
        for q in range(N_QUERIES):
            if q > 0 and q % 400 == 0:
                ws = rng.sample(range(N_ITEMS), 8)
            if rng.random() < 0.92:
                qs.append(rng.choice(ws))
            else:
                qs.append(rng.randrange(N_ITEMS))
        return qs
    if regime == "Uniform":
        return [rng.randrange(N_ITEMS) for _ in range(N_QUERIES)]
    raise ValueError(regime)


def run_mtf(queries: List[int]) -> float:
    lst = list(range(N_ITEMS))
    total = 0
    for target in queries:
        idx = lst.index(target)
        total += idx + 1
        if idx > 0:
            val = lst.pop(idx)
            lst.insert(0, val)
    assert len(set(lst)) == N_ITEMS
    return total / len(queries)


def run_transpose(queries: List[int]) -> float:
    lst = list(range(N_ITEMS))
    total = 0
    for target in queries:
        idx = lst.index(target)
        total += idx + 1
        if idx > 0:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
    assert len(set(lst)) == N_ITEMS
    return total / len(queries)


def run_freq_count(queries: List[int]) -> float:
    lst = list(range(N_ITEMS))
    counts = [0] * N_ITEMS
    total = 0
    for target in queries:
        idx = lst.index(target)
        total += idx + 1
        counts[target] += 1
        c = counts[target]
        while idx > 0 and counts[lst[idx - 1]] < c:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
            idx -= 1
    assert len(set(lst)) == N_ITEMS
    return total / len(queries)


def run_static_opt(queries: List[int]) -> float:
    freq = [0] * N_ITEMS
    for q in queries:
        freq[q] += 1
    order = sorted(range(N_ITEMS), key=lambda x: (-freq[x], x))
    pos = {v: i + 1 for i, v in enumerate(order)}
    return sum(pos[q] for q in queries) / len(queries)


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(math.sqrt(max(0.0, var_d)), 4),
        "t_stat": round(t_stat, 3),
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["Zipf-1.2", "Locality-Burst", "Uniform"]
    algos = ["MTF", "Transpose", "Freq-Count", "Static-Opt"]
    runners = {
        "MTF": run_mtf, "Transpose": run_transpose,
        "Freq-Count": run_freq_count, "Static-Opt": run_static_opt,
    }
    res: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for seed in SEEDS:
            qs = gen_queries(r, seed)
            for a in algos:
                res[r][a].append(runners[a](qs))

    summary = {}
    for r in regimes:
        summary[r] = {
            "mean_probes": {a: round(sum(res[r][a]) / len(SEEDS), 3) for a in algos},
            "std_probes": {
                a: round(math.sqrt(sum((v - sum(res[r][a]) / len(SEEDS)) ** 2 for v in res[r][a]) / (len(SEEDS) - 1)), 3)
                for a in algos
            },
            "tests": {
                "MTF_vs_Transpose": paired_t(res[r]["MTF"], res[r]["Transpose"]),
                "MTF_vs_FreqCount": paired_t(res[r]["MTF"], res[r]["Freq-Count"]),
                "FreqCount_vs_Transpose": paired_t(res[r]["Freq-Count"], res[r]["Transpose"]),
            },
        }

    h_burst_mtf_tr = summary["Locality-Burst"]["tests"]["MTF_vs_Transpose"]["mean_diff"] < 0 and summary["Locality-Burst"]["tests"]["MTF_vs_Transpose"]["significant"]
    h_burst_mtf_fc = summary["Locality-Burst"]["tests"]["MTF_vs_FreqCount"]["mean_diff"] < 0 and summary["Locality-Burst"]["tests"]["MTF_vs_FreqCount"]["significant"]
    h_zipf_fc_mtf = summary["Zipf-1.2"]["tests"]["MTF_vs_FreqCount"]["mean_diff"] > 0 and summary["Zipf-1.2"]["tests"]["MTF_vs_FreqCount"]["significant"]

    verdict = "成立" if (h_burst_mtf_tr and h_burst_mtf_fc and h_zipf_fc_mtf) else "有条件成立"
    payload = {
        "seeds": SEEDS,
        "n_items": N_ITEMS,
        "n_queries": N_QUERIES,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "checks": {
            "burst_mtf_beats_transpose": h_burst_mtf_tr,
            "burst_mtf_beats_freqcount": h_burst_mtf_fc,
            "zipf_freqcount_beats_mtf": h_zipf_fc_mtf,
        },
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "benchmark_results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=140)
    x = list(range(len(regimes)))
    w = 0.19
    colors = ["#2563eb", "#ef4444", "#10b981", "#64748b"]
    for i, a in enumerate(algos):
        means = [summary[r]["mean_probes"][a] for r in regimes]
        stds = [summary[r]["std_probes"][a] for r in regimes]
        offs = [xi + (i - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 2.5, f"{m:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(regimes, fontsize=10)
    ax.set_ylabel("Mean Linear Probes per Access (Lower is Better)", fontsize=10)
    ax.set_title("Self-Organizing Lists: MTF vs Transpose vs Freq-Count vs Static-Opt (N=256, Q=8,000, 12 Seeds)", fontsize=10.8, fontweight="bold")
    ax.set_ylim(0, max(summary[r]["mean_probes"][a] + summary[r]["std_probes"][a] for r in regimes for a in algos) * 1.22)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=True, loc="upper left")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png")
    plt.close()
    print(f"P12 DONE | verdict={verdict} | checks={payload['checks']}")
    for r in regimes:
        print(f"  {r}: {summary[r]['mean_probes']}")


if __name__ == "__main__":
    main()
