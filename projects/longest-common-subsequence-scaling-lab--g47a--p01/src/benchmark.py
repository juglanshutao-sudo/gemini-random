"""CPU-time scaling benchmark for LCS algorithms (P01 V2)."""
from __future__ import annotations

import csv
import gc
import json
import os
import random
import statistics
import time
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lcs_algos import (
    is_subsequence,
    lcs_bit_parallel_len,
    lcs_dp_2d,
    lcs_dp_2row_len,
    lcs_hirschberg,
    lcs_hunt_szymanski,
)


def make_pair(n: int, regime: str, seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    if regime == "dna_alpha4":
        alpha = "ACGT"
        return "".join(rng.choice(alpha) for _ in range(n)), "".join(rng.choice(alpha) for _ in range(n))
    if regime == "sparse_alpha64":
        alpha = [chr(33 + i) for i in range(64)]
        return "".join(rng.choice(alpha) for _ in range(n)), "".join(rng.choice(alpha) for _ in range(n))
    if regime == "high_sim_95":
        alpha = "ACGT"
        a_list = [rng.choice(alpha) for _ in range(n)]
        b_list = list(a_list)
        muts = max(1, round(n * 0.05))
        for idx in rng.sample(range(n), muts):
            others = [c for c in alpha if c != b_list[idx]]
            b_list[idx] = rng.choice(others)
        return "".join(a_list), "".join(b_list)
    raise ValueError(f"Unknown regime: {regime}")


def time_cpu_ms(fn: Callable[[], object], min_loops: int = 3, trials: int = 5) -> Dict[str, float]:
    for _ in range(2):
        fn()
    samples: List[float] = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for _ in range(trials):
            t0 = time.process_time()
            for _ in range(min_loops):
                fn()
            dt = (time.process_time() - t0) * 1000.0 / min_loops
            samples.append(dt)
    finally:
        if gc_was:
            gc.enable()
    samples.sort()
    med = statistics.median(samples)
    q1 = samples[len(samples) // 4]
    q3 = samples[(3 * len(samples)) // 4]
    return {"median_ms": med, "iqr_ms": q3 - q1, "min_ms": samples[0], "max_ms": samples[-1]}


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(root, "data")
    assets_dir = os.path.join(root, "assets")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    regimes = ["dna_alpha4", "sparse_alpha64", "high_sim_95"]
    sizes = [48, 96, 160, 240, 320]
    algos = [
        ("2D DP (full)", lambda a, b: lcs_dp_2d(a, b)[0]),
        ("2-Row DP (len)", lambda a, b: lcs_dp_2row_len(a, b)),
        ("Hirschberg (full)", lambda a, b: lcs_hirschberg(a, b)[0]),
        ("Hunt-Szymanski (full)", lambda a, b: lcs_hunt_szymanski(a, b)[0]),
        ("Bit-Parallel (len)", lambda a, b: lcs_bit_parallel_len(a, b)),
    ]

    rows = []
    for r_idx, regime in enumerate(regimes):
        for n in sizes:
            pairs = [make_pair(n, regime, seed=4701 + r_idx * 1000 + n * 10 + k) for k in range(3)]
            ref_lens = []
            for a, b in pairs:
                rl, rs = lcs_dp_2d(a, b)
                assert is_subsequence(rs, a) and is_subsequence(rs, b)
                ref_lens.append(rl)
            loops = 5 if n <= 96 else 3
            for algo_name, fn in algos:
                for (a, b), rl in zip(pairs, ref_lens):
                    assert fn(a, b) == rl
                # Aggregate across 3 independent pairs
                per_inst = [time_cpu_ms(lambda f=fn, x=a, y=b: f(x, y), min_loops=loops, trials=5) for a, b in pairs]
                meds = [x["median_ms"] for x in per_inst]
                iqrs = [x["iqr_ms"] for x in per_inst]
                rows.append({
                    "regime": regime,
                    "n": n,
                    "algorithm": algo_name,
                    "lcs_len_mean": round(statistics.mean(ref_lens), 2),
                    "median_ms": round(statistics.median(meds), 4),
                    "iqr_ms": round(max(iqrs) + (max(meds) - min(meds)) * 0.5, 4),
                    "min_ms": round(min(x["min_ms"] for x in per_inst), 4),
                    "max_ms": round(max(x["max_ms"] for x in per_inst), 4),
                })

    fields = ["regime", "n", "algorithm", "lcs_len_mean", "median_ms", "iqr_ms", "min_ms", "max_ms"]
    with open(os.path.join(data_dir, "benchmark_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(data_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P01", "rows": rows}, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), sharey=True)
    titles = {
        "dna_alpha4": "DNA Alphabet (|\u03a3|=4)",
        "sparse_alpha64": "Sparse Alphabet (|\u03a3|=64)",
        "high_sim_95": "Exact 95% Similarity (|\u03a3|=4)",
    }
    colors = {
        "2D DP (full)": "#2563eb",
        "2-Row DP (len)": "#0891b2",
        "Hirschberg (full)": "#7c3aed",
        "Hunt-Szymanski (full)": "#ea580c",
        "Bit-Parallel (len)": "#059669",
    }
    markers = {"2D DP (full)": "o", "2-Row DP (len)": "v", "Hirschberg (full)": "s", "Hunt-Szymanski (full)": "^", "Bit-Parallel (len)": "D"}

    for ax, regime in zip(axes, regimes):
        for algo_name, _ in algos:
            sub = [r for r in rows if r["regime"] == regime and r["algorithm"] == algo_name]
            xs = [r["n"] for r in sub]
            ys = [r["median_ms"] for r in sub]
            errs = [r["iqr_ms"] * 0.5 for r in sub]
            ax.errorbar(xs, ys, yerr=errs, marker=markers[algo_name], color=colors[algo_name],
                        linewidth=2, capsize=2.5, label=algo_name)
        ax.set_yscale("log")
        ax.set_title(titles[regime], fontsize=11, fontweight="bold")
        ax.set_xlabel("String Length n (a=n, b=n)")
        ax.set_xticks(sizes)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)

    axes[0].set_ylabel("CPU Median Time (ms, log scale, \u00b1IQR/2)")
    axes[2].legend(loc="center right", frameon=True, fontsize=8.5)
    fig.suptitle("LCS Scaling Benchmark (V2): Full Reconstruction vs Length-Only Tracks (3-Instance Median)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P01 V2 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    main()
