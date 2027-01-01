"""CPU-time scaling benchmark for LCS algorithms (P01)."""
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
    lcs_hirschberg,
    lcs_hunt_szymanski,
)


def make_pair(n: int, regime: str, seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    if regime == "dna_alpha4":
        alpha = "ACGT"
        a = "".join(rng.choice(alpha) for _ in range(n))
        b = "".join(rng.choice(alpha) for _ in range(n))
        return a, b
    if regime == "sparse_alpha64":
        alpha = [chr(33 + i) for i in range(64)]
        a = "".join(rng.choice(alpha) for _ in range(n))
        b = "".join(rng.choice(alpha) for _ in range(n))
        return a, b
    if regime == "high_sim_95":
        alpha = "ACGT"
        a_list = [rng.choice(alpha) for _ in range(n)]
        b_list = list(a_list)
        muts = max(1, n // 20)
        for idx in rng.sample(range(n), muts):
            b_list[idx] = rng.choice(alpha)
        return "".join(a_list), "".join(b_list)
    raise ValueError(f"Unknown regime: {regime}")


def time_cpu_ms(fn: Callable[[], object], min_loops: int = 3, trials: int = 5) -> Dict[str, float]:
    fn()  # warmup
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
        ("2D DP", lambda a, b: lcs_dp_2d(a, b)[0]),
        ("Hirschberg", lambda a, b: lcs_hirschberg(a, b)[0]),
        ("Hunt-Szymanski", lambda a, b: lcs_hunt_szymanski(a, b)[0]),
        ("Bit-Parallel", lambda a, b: lcs_bit_parallel_len(a, b)),
    ]

    rows = []
    for r_idx, regime in enumerate(regimes):
        for n in sizes:
            a, b = make_pair(n, regime, seed=4701 + r_idx * 100 + n)
            ref_len, ref_seq = lcs_dp_2d(a, b)
            assert is_subsequence(ref_seq, a) and is_subsequence(ref_seq, b)
            loops = 4 if n <= 96 else 3
            for algo_name, fn in algos:
                got = fn(a, b)
                assert got == ref_len, f"{algo_name} mismatch on {regime} n={n}: {got} != {ref_len}"
                stats = time_cpu_ms(lambda f=fn, x=a, y=b: f(x, y), min_loops=loops, trials=5)
                rows.append({
                    "regime": regime,
                    "n": n,
                    "algorithm": algo_name,
                    "lcs_len": ref_len,
                    "median_ms": round(stats["median_ms"], 4),
                    "iqr_ms": round(stats["iqr_ms"], 4),
                })

    csv_path = os.path.join(data_dir, "benchmark_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "lcs_len", "median_ms", "iqr_ms"])
        w.writeheader()
        w.writerows(rows)

    json_path = os.path.join(data_dir, "benchmark_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P01", "rows": rows}, f, indent=2)

    # Plot 3 panels
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    titles = {
        "dna_alpha4": "DNA Alphabet (|Sigma|=4)",
        "sparse_alpha64": "Sparse Alphabet (|Sigma|=64)",
        "high_sim_95": "High Similarity (95% Match, |Sigma|=4)",
    }
    colors = {
        "2D DP": "#2563eb",
        "Hirschberg": "#7c3aed",
        "Hunt-Szymanski": "#ea580c",
        "Bit-Parallel": "#059669",
    }
    markers = {"2D DP": "o", "Hirschberg": "s", "Hunt-Szymanski": "^", "Bit-Parallel": "D"}

    for ax, regime in zip(axes, regimes):
        for algo_name, _ in algos:
            sub = [r for r in rows if r["regime"] == regime and r["algorithm"] == algo_name]
            xs = [r["n"] for r in sub]
            ys = [max(r["median_ms"], 1e-4) for r in sub]
            ax.plot(xs, ys, marker=markers[algo_name], color=colors[algo_name], linewidth=2, label=algo_name)
        ax.set_yscale("log")
        ax.set_title(titles[regime], fontsize=11, fontweight="bold")
        ax.set_xlabel("String Length n (a=n, b=n)")
        ax.set_xticks(sizes)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)

    axes[0].set_ylabel("CPU Median Time (ms, log scale)")
    axes[2].legend(loc="upper left", frameon=True, fontsize=9)
    fig.suptitle("LCS Scaling Benchmark: 2D DP vs Hirschberg vs Hunt-Szymanski vs Bit-Parallel", fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P01 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    main()
