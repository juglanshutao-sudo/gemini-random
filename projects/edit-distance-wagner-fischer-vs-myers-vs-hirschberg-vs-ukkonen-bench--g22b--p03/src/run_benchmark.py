#!/usr/bin/env python3
"""Benchmark runner for Edit Distance algorithms (P03)."""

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
from edit_algos import generate_mutated_pair, hirschberg_align, rolling_dp, ukkonen_banded, wagner_fischer_full


def stats(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    algos = [
        ("Wagner-Fischer", wagner_fischer_full, "#dc2626"),
        ("Rolling DP", rolling_dp, "#2563eb"),
        ("Hirschberg (Align)", lambda a, b: hirschberg_align(a, b)[0], "#ea580c"),
        ("Ukkonen Banded", ukkonen_banded, "#16a34a"),
    ]

    ns = [80, 160, 260, 380]
    scale_ms = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in algos}
    for n in ns:
        for name, fn, _ in algos:
            ts = []
            for s in range(8):
                a, b = generate_mutated_pair(n, edit_rate=0.04, seed=s + n)
                t0 = time.perf_counter()
                fn(a, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
            st = stats(ts)
            for k in ("med", "p25", "p75"):
                scale_ms[name][k].append(st[k])

    rates = [0.01, 0.05, 0.15, 0.35]
    rate_ms = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in algos}
    for rate in rates:
        for name, fn, _ in algos:
            ts = []
            for s in range(8):
                a, b = generate_mutated_pair(240, edit_rate=rate, seed=500 + s)
                t0 = time.perf_counter()
                fn(a, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
            st = stats(ts)
            for k in ("med", "p25", "p75"):
                rate_ms[name][k].append(st[k])

    # Theoretical peak cell storage at n=380 (cells)
    mem_cells = {"Wagner-Fischer": 381 * 381, "Rolling DP": 2 * 381, "Hirschberg (Align)": 4 * 381, "Ukkonen Banded": 2 * 32}

    (out_dir / "edit_metrics.json").write_text(json.dumps({
        "ns": ns, "scale_ms": scale_ms, "rates": rates, "rate_ms": rate_ms, "mem_cells_n380": mem_cells
    }, indent=2))

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8))
    fig.suptitle("Edit Distance Benchmark: Wagner-Fischer vs Rolling DP vs Hirschberg vs Ukkonen Banded (g22b P03)", fontsize=12, fontweight="bold", y=0.98)

    ax = axes[0]
    for name, _, col in algos:
        ax.plot(ns, scale_ms[name]["med"], "o-", color=col, lw=2.0, label=name)
        ax.fill_between(ns, scale_ms[name]["p25"], scale_ms[name]["p75"], color=col, alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Sequence Length n (4% edit rate)")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("A. Length Scaling (8 seeds)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    ax = axes[1]
    for name, _, col in algos:
        ax.plot([r * 100 for r in rates], rate_ms[name]["med"], "s-", color=col, lw=2.0, label=name)
        ax.fill_between([r * 100 for r in rates], rate_ms[name]["p25"], rate_ms[name]["p75"], color=col, alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Mutation Rate (%) (n=240)")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("B. Edit-Distance Sensitivity (Ukkonen Crossover)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    ax = axes[2]
    ys = np.arange(len(algos))
    vals = [mem_cells[name] for name, _, _ in algos]
    cols = [col for _, _, col in algos]
    ax.barh(ys, vals, color=cols, alpha=0.88)
    ax.set_xscale("log")
    ax.set_yticks(ys)
    ax.set_yticklabels([name for name, _, _ in algos])
    ax.set_xlim(10, max(vals) * 8)
    for y_i, v in zip(ys, vals):
        ax.text(v * 1.2, y_i, f"{v:,} cells", va="center", fontsize=8.5, fontweight="bold")
    ax.set_xlabel("DP Table Cells Retained (Log)")
    ax.set_title("C. Asymptotic Space Footprint (n=380)", fontweight="bold")
    ax.grid(True, which="both", axis="x", alpha=0.2)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), fontsize=9.2, frameon=True)
    fig.tight_layout(rect=[0, 0.08, 1, 0.93])
    fig.savefig(out_dir / "edit_benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V1 complete")


if __name__ == "__main__":
    main()
