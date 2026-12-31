#!/usr/bin/env python3
"""Batch 58 P11: Self-Organizing Lists (MTF vs Transpose vs Frequency Count vs Static)."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1101, 1113))  # 12 seeds
N_KEYS = 128
N_OPS = 4000
T_CRIT_11 = 2.201


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, float | bool]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant": abs(t_stat) > T_CRIT_11,
    }


def gen_zipf_stream(rng: random.Random, n_keys: int, n_ops: int, s: float = 1.2) -> List[int]:
    weights = [1.0 / ((i + 1) ** s) for i in range(n_keys)]
    total = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / total
        cdf.append(acc)
    # Random permutation so initial list order is not oracle-sorted
    perm = list(range(n_keys))
    rng.shuffle(perm)
    stream = []
    for _ in range(n_ops):
        u = rng.random()
        lo, hi = 0, n_keys - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if cdf[mid] < u:
                lo = mid + 1
            else:
                hi = mid
        stream.append(perm[lo])
    return stream


def gen_burst_stream(rng: random.Random, n_keys: int, n_ops: int, phase_len: int = 500) -> List[int]:
    stream = []
    n_phases = n_ops // phase_len
    for _ in range(n_phases):
        hot = rng.sample(range(n_keys), 8)
        for _ in range(phase_len):
            if rng.random() < 0.85:
                stream.append(rng.choice(hot))
            else:
                stream.append(rng.randrange(n_keys))
    return stream


def gen_uniform_stream(rng: random.Random, n_keys: int, n_ops: int) -> List[int]:
    return [rng.randrange(n_keys) for _ in range(n_ops)]


def sim_static(stream: List[int], n_keys: int) -> float:
    lst = list(range(n_keys))
    pos = {k: i + 1 for i, k in enumerate(lst)}
    return sum(pos[x] for x in stream) / len(stream)


def sim_mtf(stream: List[int], n_keys: int) -> float:
    lst = list(range(n_keys))
    total = 0
    for x in stream:
        idx = lst.index(x)
        total += idx + 1
        if idx > 0:
            lst.pop(idx)
            lst.insert(0, x)
    return total / len(stream)


def sim_transpose(stream: List[int], n_keys: int) -> float:
    lst = list(range(n_keys))
    total = 0
    for x in stream:
        idx = lst.index(x)
        total += idx + 1
        if idx > 0:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
    return total / len(stream)


def sim_freq_count(stream: List[int], n_keys: int) -> float:
    lst = list(range(n_keys))
    freq = [0] * n_keys
    total = 0
    for x in stream:
        idx = lst.index(x)
        total += idx + 1
        freq[x] += 1
        fx = freq[x]
        while idx > 0 and freq[lst[idx - 1]] < fx:
            lst[idx], lst[idx - 1] = lst[idx - 1], lst[idx]
            idx -= 1
    return total / len(stream)


def run() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = {
        "zipf_1_2": gen_zipf_stream,
        "temporal_burst": gen_burst_stream,
        "uniform": gen_uniform_stream,
    }
    algos = {
        "MTF": sim_mtf,
        "Transpose": sim_transpose,
        "FreqCount": sim_freq_count,
        "Static": sim_static,
    }

    raw: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}
    for seed in SEEDS:
        for rname, gen_fn in regimes.items():
            rng = random.Random(seed * 100 + list(regimes.keys()).index(rname))
            stream = gen_fn(rng, N_KEYS, N_OPS)
            for aname, sim_fn in algos.items():
                raw[rname][aname].append(sim_fn(stream, N_KEYS))

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for rname in regimes:
        summary[rname] = {}
        for aname in algos:
            vals = raw[rname][aname]
            summary[rname][aname] = {
                "mean_probes": round(float(np.mean(vals)), 3),
                "std_probes": round(float(np.std(vals, ddof=1)), 3),
            }

    tests = {
        "burst_mtf_vs_freqcount": paired_t_test(raw["temporal_burst"]["MTF"], raw["temporal_burst"]["FreqCount"]),
        "burst_mtf_vs_transpose": paired_t_test(raw["temporal_burst"]["MTF"], raw["temporal_burst"]["Transpose"]),
        "zipf_mtf_vs_freqcount": paired_t_test(raw["zipf_1_2"]["MTF"], raw["zipf_1_2"]["FreqCount"]),
        "uniform_mtf_vs_static": paired_t_test(raw["uniform"]["MTF"], raw["uniform"]["Static"]),
    }

    burst_win = (
        tests["burst_mtf_vs_freqcount"]["significant"]
        and tests["burst_mtf_vs_freqcount"]["mean_diff"] < 0
        and tests["burst_mtf_vs_transpose"]["significant"]
        and tests["burst_mtf_vs_transpose"]["mean_diff"] < 0
    )
    zipf_fc_win = (
        tests["zipf_mtf_vs_freqcount"]["significant"]
        and tests["zipf_mtf_vs_freqcount"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (burst_win and zipf_fc_win) else "部分成立"

    payload = {
        "experiment": "self-organizing-list-mtf-transpose-fc-lab--gem58d1--p11",
        "seeds": SEEDS,
        "n_keys": N_KEYS,
        "n_ops": N_OPS,
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
        "verdict_reason": (
            f"MTF wins temporal_burst ({summary['temporal_burst']['MTF']['mean_probes']} vs "
            f"FreqCount {summary['temporal_burst']['FreqCount']['mean_probes']}, t={tests['burst_mtf_vs_freqcount']['t_stat']}), "
            f"but loses stationary Zipf s=1.2 to FreqCount ({summary['zipf_1_2']['MTF']['mean_probes']} vs "
            f"{summary['zipf_1_2']['FreqCount']['mean_probes']}, t={tests['zipf_mtf_vs_freqcount']['t_stat']})."
        ),
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    r_labels = ["Stationary Zipf (s=1.2)", "Temporal Burst (8-key shift)", "Uniform Random"]
    r_keys = ["zipf_1_2", "temporal_burst", "uniform"]
    a_names = ["MTF", "Transpose", "FreqCount", "Static"]
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    x = np.arange(len(r_keys))
    width = 0.19

    max_y = 0.0
    for idx, (aname, col) in enumerate(zip(a_names, colors)):
        means = [summary[r][aname]["mean_probes"] for r in r_keys]
        stds = [summary[r][aname]["std_probes"] for r in r_keys]
        max_y = max(max_y, max(m + s for m, s in zip(means, stds)))
        bars = ax.bar(x + (idx - 1.5) * width, means, width, yerr=stds, capsize=3, label=aname, color=col, alpha=0.92)
        for bar, m, s in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + s + 1.2, f"{m:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Mean Linear Probe Depth (lower is better)")
    ax.set_title("Self-Organizing Lists (N=128, 4,000 ops, 12 seeds): MTF vs Transpose vs FreqCount vs Static")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels)
    ax.set_ylim(0, max_y * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper left", ncol=4)
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict} | {payload['verdict_reason']}")


if __name__ == "__main__":
    run()
