#!/usr/bin/env python3
"""Benchmark runner for Max-Cut solvers (P01)."""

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
from maxcut_algos import generate_graph, maxcut_exact, maxcut_greedy, maxcut_gw_sdp, maxcut_local_search


def stats(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    algos = [
        ("Greedy (0.5x)", lambda W, s: maxcut_greedy(W)),
        ("1-Flip LS (1x)", lambda W, s: maxcut_local_search(W, seed=s, restarts=1)),
        ("1-Flip LS (8x)", lambda W, s: maxcut_local_search(W, seed=s, restarts=8)),
        ("GW-SDP (BM)", lambda W, s: maxcut_gw_sdp(W, seed=s)),
    ]

    regimes = ["er", "weighted_er", "bipartite_noisy"]
    ratios = {r: {} for r in regimes}
    for r in regimes:
        for name, fn in algos:
            rs = []
            for s in range(12):
                W = generate_graph(16, r, seed=s)
                opt, _ = maxcut_exact(W)
                val, _ = fn(W, s)
                rs.append(val / max(opt, 1e-12))
            ratios[r][name] = stats(rs)

    ns = [20, 40, 60, 80]
    scale_ms = {name: {"med": [], "p25": [], "p75": []} for name, _ in algos}
    scale_cut = {name: {"med": [], "p25": [], "p75": []} for name, _ in algos}
    for n in ns:
        for name, fn in algos:
            ts, cs = [], []
            for s in range(10):
                W = generate_graph(n, "er", seed=100 + s + n)
                t0 = time.perf_counter()
                val, _ = fn(W, s)
                ts.append((time.perf_counter() - t0) * 1000.0)
                cs.append(val)
            st_t, st_c = stats(ts), stats(cs)
            for k in ("med", "p25", "p75"):
                scale_ms[name][k].append(st_t[k])
                scale_cut[name][k].append(st_c[k])

    (out_dir / "maxcut_metrics.json").write_text(json.dumps({
        "n_exact": 16, "ratios": ratios, "ns": ns, "scale_ms": scale_ms, "scale_cut": scale_cut
    }, indent=2))

    colors = {"Greedy (0.5x)": "#64748b", "1-Flip LS (1x)": "#2563eb", "1-Flip LS (8x)": "#16a34a", "GW-SDP (BM)": "#ea580c"}
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8))
    fig.suptitle("Max-Cut Approximation: Goemans-Williamson SDP (BM) vs Greedy vs 1-Flip Local Search (g22b P01)", fontsize=12, fontweight="bold", y=0.98)

    ax = axes[0]
    x = np.arange(len(regimes))
    w = 0.19
    for i, (name, _) in enumerate(algos):
        meds = [ratios[r][name]["med"] for r in regimes]
        lo = [ratios[r][name]["med"] - ratios[r][name]["p25"] for r in regimes]
        hi = [ratios[r][name]["p75"] - ratios[r][name]["med"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, meds, width=w, color=colors[name], label=name, zorder=3)
        ax.errorbar(x + (i - 1.5) * w, meds, yerr=[lo, hi], fmt="none", ecolor="#0f172a", capsize=2.5, lw=1.0, zorder=4)
    ax.axhline(0.87856, ls="--", color="#dc2626", lw=1.2, label="GW 0.87856 Guarantee")
    ax.set_xticks(x)
    ax.set_xticklabels(["ER (p=0.35)", "Weighted ER", "Noisy Bipartite"])
    ax.set_ylim(0.75, 1.02)
    ax.set_ylabel("Cut / Exact OPT (N=16, IQR)")
    ax.set_title("A. Approximation Ratio vs Exact (12 seeds)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    for name, _ in algos:
        ax.plot(ns, scale_cut[name]["med"], "o-", color=colors[name], lw=2.0, label=name)
        ax.fill_between(ns, scale_cut[name]["p25"], scale_cut[name]["p75"], color=colors[name], alpha=0.14)
    ax.set_xlabel("Vertices N")
    ax.set_ylabel("Median Cut Weight (IQR)")
    ax.set_title("B. Cut Quality Scaling (ER, 10 seeds)", fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[2]
    for name, _ in algos:
        ax.plot(ns, scale_ms[name]["med"], "s-", color=colors[name], lw=2.0, label=name)
        ax.fill_between(ns, scale_ms[name]["p25"], scale_ms[name]["p75"], color=colors[name], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Vertices N")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("C. Single-Thread Runtime Scaling", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.01), fontsize=8.8, frameon=True)
    fig.tight_layout(rect=[0, 0.08, 1, 0.93])
    fig.savefig(out_dir / "maxcut_benchmark.png", dpi=150)
    plt.close(fig)
    print("P01 V1 complete")


if __name__ == "__main__":
    main()
