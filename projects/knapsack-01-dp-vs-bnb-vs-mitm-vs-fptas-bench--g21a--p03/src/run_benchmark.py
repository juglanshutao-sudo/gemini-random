#!/usr/bin/env python3
"""Benchmark runner & V2 chart generator for 0-1 Knapsack solvers (P03)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from knapsack_algos import (
    generate_pisinger_instance,
    knapsack_bnb,
    knapsack_dp,
    knapsack_fptas,
    knapsack_mitm,
)


def stats(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=np.float64)
    return {
        "med": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "min": float(np.min(a)),
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Panel A: Scaling (Uncorrelated, max_w=1000, n=14..30, 10 seeds)
    ns = [14, 18, 22, 26, 30]
    seeds = list(range(10))
    algos = [
        ("Exact DP", lambda w, v, c: knapsack_dp(w, v, c)),
        ("Branch & Bound", lambda w, v, c: _checked_bnb(w, v, c)),
        ("Meet-in-Middle", lambda w, v, c: knapsack_mitm(w, v, c)),
        ("FPTAS (ε=0.1)", lambda w, v, c: knapsack_fptas(w, v, c, eps=0.1)),
    ]

    def _checked_bnb(w, v, c):
        ans, ok = knapsack_bnb(w, v, c)
        assert ok, "BnB exceeded node limit in scaling sweep"
        return ans

    scale_ms: dict[str, dict[str, list[float]]] = {name: {"med": [], "p25": [], "p75": []} for name, _ in algos}
    for n in ns:
        for name, fn in algos:
            ts = []
            for s in seeds:
                w, v, c = generate_pisinger_instance(n, "uncorrelated", max_w=1000, seed=s + n * 100)
                t0 = time.perf_counter()
                fn(w, v, c)
                ts.append((time.perf_counter() - t0) * 1000.0)
            st = stats(ts)
            for k in ("med", "p25", "p75"):
                scale_ms[name][k].append(st[k])

    # Panel B: Pisinger Regimes (n=22, max_w=500, 12 seeds)
    regimes = ["uncorrelated", "weakly_corr", "strongly_corr", "subset_sum"]
    regime_ms: dict[str, dict[str, dict]] = {r: {} for r in regimes}
    for r in regimes:
        for name, fn in algos:
            ts = []
            for s in range(12):
                w, v, c = generate_pisinger_instance(22, r, max_w=500, seed=500 + s)
                t0 = time.perf_counter()
                if name == "Branch & Bound":
                    _, ok = knapsack_bnb(w, v, c, node_limit=250000)
                    if not ok:
                        ts.append(250.0)
                        continue
                else:
                    fn(w, v, c)
                ts.append((time.perf_counter() - t0) * 1000.0)
            regime_ms[r][name] = stats(ts)

    # Panel C: FPTAS epsilon-frontier on strongly_corr (n=24, max_w=500, 12 seeds)
    eps_list = [0.05, 0.1, 0.25, 0.5]
    fptas_frontier = []
    for eps in eps_list:
        gaps, ts = [], []
        for s in range(12):
            w, v, c = generate_pisinger_instance(24, "strongly_corr", max_w=500, seed=900 + s)
            opt = knapsack_dp(w, v, c)
            t0 = time.perf_counter()
            val = knapsack_fptas(w, v, c, eps=eps)
            ts.append((time.perf_counter() - t0) * 1000.0)
            gaps.append(max(0.0, (opt - val) / opt * 100.0))
        fptas_frontier.append({"eps": eps, "gap_pct": stats(gaps), "ms": stats(ts)})

    metrics = {
        "ns": ns,
        "scale_ms": scale_ms,
        "regime_max_w": 500,
        "regime_n": 22,
        "regime_ms": regime_ms,
        "fptas_frontier": fptas_frontier,
    }
    (out_dir / "knapsack_metrics.json").write_text(json.dumps(metrics, indent=2))

    # Plot V2
    plt.rcParams.update({"font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9))
    fig.suptitle(
        "0-1 Knapsack V2: Exact DP vs BnB vs Linear-Merge MITM vs Fixed FPTAS (Batch g21a P03)",
        fontsize=12.2, fontweight="bold", y=0.98,
    )
    colors = {"Exact DP": "#dc2626", "Branch & Bound": "#2563eb", "Meet-in-Middle": "#16a34a", "FPTAS (ε=0.1)": "#ea580c"}

    ax = axes[0]
    for name, _ in algos:
        c = colors[name]
        ax.plot(ns, scale_ms[name]["med"], "o-", color=c, lw=2.0, label=name)
        ax.fill_between(ns, scale_ms[name]["p25"], scale_ms[name]["p75"], color=c, alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Items n")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("A. Scaling (Uncorrelated, W_max=1000, 10 seeds)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    # Panel B: Grouped log-scale dot-plot with IQR whiskers
    ax = axes[1]
    xr = np.arange(len(regimes))
    offsets = np.linspace(-0.26, 0.26, len(algos))
    for ai, (name, _) in enumerate(algos):
        meds = [regime_ms[r][name]["med"] for r in regimes]
        lo = [max(0.0, regime_ms[r][name]["med"] - regime_ms[r][name]["p25"]) for r in regimes]
        hi = [max(0.0, regime_ms[r][name]["p75"] - regime_ms[r][name]["med"]) for r in regimes]
        ax.errorbar(xr + offsets[ai], meds, yerr=[lo, hi], fmt="o", markersize=6.5, color=colors[name], capsize=3, lw=1.3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(xr)
    ax.set_xticklabels(["Uncorr", "Weak Corr", "Strong Corr", "Subset Sum"], fontsize=8.8)
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("B. Pisinger Regimes (n=22, W_max=500, 12 seeds)", fontweight="bold")
    ax.grid(True, which="both", axis="y", alpha=0.2)

    # Panel C: FPTAS ε-frontier (Runtime vs Approximation Gap)
    ax = axes[2]
    f_ms = [e["ms"]["med"] for e in fptas_frontier]
    f_gap = [e["gap_pct"]["med"] for e in fptas_frontier]
    f_eps = [e["eps"] for e in fptas_frontier]
    ax.plot(f_eps, f_ms, "s-", color="#ea580c", lw=2.0, label="Median Runtime (ms)")
    ax.set_xlabel("Approximation Parameter ε")
    ax.set_ylabel("Median Runtime (ms)", color="#ea580c")
    ax.set_title("C. FPTAS ε-Sweep (Strong Corr, n=24, 12 seeds)", fontweight="bold")
    ax.grid(alpha=0.25)
    ax2 = ax.twinx()
    ax2.plot(f_eps, f_gap, "d--", color="#0f172a", lw=1.6, label="Median Gap vs OPT (%)")
    ax2.set_ylabel("Median Gap vs OPT (%)", color="#0f172a")
    for e_val, m_val, g_val in zip(f_eps, f_ms, f_gap):
        ax2.annotate(f"{g_val:.2f}%", (e_val, g_val), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=8)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), fontsize=9.2, frameon=True)
    fig.tight_layout(rect=[0, 0.07, 1, 0.93])
    fig.savefig(out_dir / "knapsack_benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V2 complete")


if __name__ == "__main__":
    main()
