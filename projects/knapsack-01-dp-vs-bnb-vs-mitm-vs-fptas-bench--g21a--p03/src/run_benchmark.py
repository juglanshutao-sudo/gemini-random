"""0-1 Knapsack Benchmark (Batch g21a P03 V1)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from knapsack_algos import gen_knapsack_instance, knapsack_dp, knapsack_bnb, knapsack_mitm, knapsack_fptas


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Panel A: Scaling on Uncorrelated N=14..30 (large weights W_max=2000 so DP is heavy!)
    ns = [14, 18, 22, 26, 30]
    algos = [
        ("Exact DP (O(nW))", lambda w, v, c: knapsack_dp(w, v, c)),
        ("Branch & Bound", lambda w, v, c: knapsack_bnb(w, v, c)[0]),
        ("Meet-in-Middle", lambda w, v, c: knapsack_mitm(w, v, c)),
        ("FPTAS (ε=0.1)", lambda w, v, c: knapsack_fptas(w, v, c, eps=0.1)),
    ]
    scale_ms = {k: [] for k, _ in algos}
    for n in ns:
        insts = [gen_knapsack_instance(n, 300 + n + s, "uncorrelated", max_w=1000) for s in range(5)]
        for name, fn in algos:
            ts = []
            for w, v, c in insts:
                t0 = time.perf_counter()
                fn(w, v, c)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scale_ms[name].append(float(np.median(ts)))

    # Panel B: Pisinger Regimes at N=22 (uncorrelated vs weakly_corr vs strongly_corr)
    regimes = ["uncorrelated", "weakly_corr", "strongly_corr"]
    reg_ms = {r: {} for r in regimes}
    fptas_ratio = {}
    for r in regimes:
        insts = [gen_knapsack_instance(22, 500 + s, r, max_w=500) for s in range(5)]
        opts = [knapsack_dp(w, v, c) for w, v, c in insts]
        for name, fn in algos:
            ts = []
            ratios = []
            for (w, v, c), opt in zip(insts, opts):
                t0 = time.perf_counter()
                val = fn(w, v, c)
                ts.append((time.perf_counter() - t0) * 1000.0)
                if name.startswith("FPTAS"):
                    ratios.append(val / opt)
            reg_ms[r][name] = float(np.median(ts))
            if ratios:
                fptas_ratio[r] = float(np.min(ratios))

    metrics = {"ns": ns, "scale_ms": scale_ms, "regimes_n22_ms": reg_ms, "fptas_min_ratio": fptas_ratio}
    (out_dir / "knapsack_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), dpi=150)
    colors = ["#d62728", "#1f77b4", "#2ca02c", "#ff7f0e"]
    names = [k for k, _ in algos]

    ax = axes[0]
    for name, c in zip(names, colors):
        ax.semilogy(ns, scale_ms[name], marker="o", linewidth=2, color=c, label=name)
    ax.set_title("A. Scaling (Uncorrelated, W_max=1000)", fontweight="bold")
    ax.set_xlabel("Items n")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1]
    x = np.arange(len(regimes))
    w = 0.2
    for i, (name, c) in enumerate(zip(names, colors)):
        vals = [reg_ms[r][name] for r in regimes]
        ax.bar(x + (i - 1.5) * w, vals, width=w, color=c, label=name, alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Uncorrelated", "Weakly Corr", "Strongly Corr"], fontsize=8.5)
    ax.set_title("B. Pisinger Regimes Runtime (n=22)", fontweight="bold")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", axis="y", alpha=0.25)

    ax = axes[2]
    rvals = [fptas_ratio[r] * 100.0 for r in regimes]
    bars = ax.bar(["Uncorrelated", "Weakly Corr", "Strongly Corr"], rvals, color="#ff7f0e", alpha=0.9)
    ax.axhline(90.0, color="#d62728", linestyle="--", label="1−ε = 90% Guarantee")
    ax.set_ylim(85, 102)
    for b, rv in zip(bars, rvals):
        ax.text(b.get_x() + b.get_width() / 2, rv + 0.3, f"{rv:.2f}%", ha="center", va="bottom", fontsize=8.5)
    ax.set_title("C. FPTAS (ε=0.1) Worst-Case Ratio", fontweight="bold")
    ax.set_ylabel("Min Achieved Value / OPT (%)")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, axis="y", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("0-1 Knapsack Solvers: DP vs Branch-and-Bound vs Meet-in-the-Middle vs FPTAS (Batch g21a P03)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "knapsack_benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V1 benchmark complete.")


if __name__ == "__main__":
    main()
