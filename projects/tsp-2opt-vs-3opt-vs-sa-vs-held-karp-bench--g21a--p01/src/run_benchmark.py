#!/usr/bin/env python3
"""Benchmark runner & V2 chart generator for Euclidean TSP solvers (P01)."""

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
from tsp_algos import (
    distance_matrix,
    held_karp_exact,
    mst_2approx,
    tsp_2opt,
    tsp_or_opt,
    tsp_simulated_annealing,
)


def make_coords(n: int, regime: str, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if regime == "uniform":
        return rng.random((n, 2))
    centers = np.array([[0.2, 0.2], [0.8, 0.25], [0.25, 0.8], [0.78, 0.78]])
    cid = rng.integers(0, len(centers), size=n)
    return centers[cid] + rng.normal(0.0, 0.06, size=(n, 2))


def stats_dict(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=np.float64)
    return {
        "med": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "max": float(np.max(a)),
        "mean": float(np.mean(a)),
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    algos = [
        ("MST-2x", mst_2approx),
        ("2-opt", tsp_2opt),
        ("2-opt+Or-opt", tsp_or_opt),
        ("SA (scaled)", lambda D: tsp_simulated_annealing(D, steps=None, seed=42)),
    ]

    # Panel A: Optimality gap vs Held-Karp exact (N=14, 16 seeds)
    n_exact = 14
    seeds_a = list(range(100, 116))
    gap_results: dict[str, dict[str, dict]] = {}
    hk_times = []
    for regime in ("uniform", "clustered"):
        gap_results[regime] = {}
        raw_gaps = {name: [] for name, _ in algos}
        for s in seeds_a:
            D = distance_matrix(make_coords(n_exact, regime, s))
            t0 = time.perf_counter()
            opt, _ = held_karp_exact(D)
            if regime == "uniform":
                hk_times.append((time.perf_counter() - t0) * 1000.0)
            for name, fn in algos:
                val, _ = fn(D)
                raw_gaps[name].append(max(0.0, (val - opt) / opt * 100.0))
        for name, _ in algos:
            gap_results[regime][name] = stats_dict(raw_gaps[name])

    # Panels B & C: Scaling N=15..60 (10 seeds per N, uniform)
    ns = [15, 25, 35, 45, 60]
    seeds_b = list(range(200, 210))
    scale_len: dict[str, dict[str, list[float]]] = {name: {"med": [], "p25": [], "p75": []} for name, _ in algos}
    scale_ms: dict[str, dict[str, list[float]]] = {name: {"med": [], "p25": [], "p75": []} for name, _ in algos}
    for n in ns:
        for name, fn in algos:
            lens, times = [], []
            for s in seeds_b:
                D = distance_matrix(make_coords(n, "uniform", s + n))
                t0 = time.perf_counter()
                val, _ = fn(D)
                times.append((time.perf_counter() - t0) * 1000.0)
                lens.append(val)
            st_l, st_t = stats_dict(lens), stats_dict(times)
            for k in ("med", "p25", "p75"):
                scale_len[name][k].append(st_l[k])
                scale_ms[name][k].append(st_t[k])

    hk_med_ms = float(np.median(hk_times))
    metrics = {
        "n_exact": n_exact,
        "seeds_exact": len(seeds_a),
        "seeds_scaling": len(seeds_b),
        "held_karp_n14_med_ms": hk_med_ms,
        "gaps_pct": gap_results,
        "ns": ns,
        "scale_len": scale_len,
        "scale_ms": scale_ms,
    }
    (out_dir / "tsp_metrics.json").write_text(json.dumps(metrics, indent=2))

    # Plot V2 (resolve color collision, symlog Panel A, IQR bands, Held-Karp marker)
    plt.rcParams.update({"font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9))
    fig.suptitle(
        "Euclidean TSP V2: Held-Karp Exact vs MST-2x vs 2-opt vs 2-opt+Or-opt vs Size-Scaled SA (Batch g21a P01)",
        fontsize=12.5, fontweight="bold", y=0.98,
    )

    # Panel A: Optimality Gap (mean + p75 whisker on symlog, neutral regime colors)
    ax = axes[0]
    x = np.arange(len(algos))
    w = 0.36
    reg_styles = [("uniform", "Uniform", "#334155", ""), ("clustered", "Clustered", "#94a3b8", "///")]
    for idx, (reg, label, color, hatch) in enumerate(reg_styles):
        means = [gap_results[reg][name]["mean"] for name, _ in algos]
        p75s = [gap_results[reg][name]["p75"] for name, _ in algos]
        maxs = [gap_results[reg][name]["max"] for name, _ in algos]
        offs = x + (idx - 0.5) * w
        bars = ax.bar(offs, means, width=w, color=color, hatch=hatch, edgecolor="#1e293b", label=label, zorder=3)
        yerr_hi = [max(0.0, m - mu) for mu, m in zip(means, maxs)]
        ax.errorbar(offs, means, yerr=[np.zeros(len(means)), yerr_hi], fmt="none", ecolor="#0f172a", capsize=3, lw=1.0, zorder=4)
        for bar, mu, mx in zip(bars, means, maxs):
            txt = f"{mu:.1f}%" if mu >= 0.1 else f"{mu:.2f}%"
            ax.text(bar.get_x() + bar.get_width() / 2, max(mx, 0.25) + 0.6, txt, ha="center", va="bottom", fontsize=7.0, rotation=45)
    ax.set_xticks(x)
    ax.set_xticklabels([name for name, _ in algos], fontsize=8.5)
    ax.set_ylabel("Mean Gap vs Exact OPT (%, whisker=max)")
    ax.set_title(f"A. Optimality Gap vs Held-Karp (N={n_exact}, 16 seeds)", fontweight="bold")
    ax.set_ylim(0, max(gap_results["uniform"]["MST-2x"]["max"], 30) * 1.25)
    ax.grid(axis="y", alpha=0.25, zorder=0)
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)

    colors = {"MST-2x": "#64748b", "2-opt": "#2563eb", "2-opt+Or-opt": "#16a34a", "SA (scaled)": "#ea580c"}
    # Panel B: Tour Length Scaling with IQR bands
    ax = axes[1]
    for name, _ in algos:
        c = colors[name]
        ax.plot(ns, scale_len[name]["med"], "o-", color=c, lw=2.0, label=name)
        ax.fill_between(ns, scale_len[name]["p25"], scale_len[name]["p75"], color=c, alpha=0.14)
    ax.set_xlabel("Cities N")
    ax.set_ylabel("Median Tour Length (IQR shaded)")
    ax.set_title("B. Tour Length Scaling (Uniform, 10 seeds)", fontweight="bold")
    ax.grid(alpha=0.25)

    # Panel C: Runtime Scaling (log y, Held-Karp reference marker)
    ax = axes[2]
    for name, _ in algos:
        c = colors[name]
        ax.plot(ns, scale_ms[name]["med"], "s-", color=c, lw=2.0, label=name)
        ax.fill_between(ns, scale_ms[name]["p25"], scale_ms[name]["p75"], color=c, alpha=0.14)
    ax.scatter([14], [hk_med_ms], marker="*", s=160, color="#dc2626", zorder=5, label=f"Held-Karp N=14 ({hk_med_ms:.0f} ms)")
    ax.set_yscale("log")
    ax.set_xlabel("Cities N")
    ax.set_ylabel("Median Runtime (ms, Log, IQR shaded)")
    ax.set_title("C. Single-Thread Runtime Scaling (SA=4N² steps)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    handles, labels = axes[2].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.01), fontsize=9.0, frameon=True)
    fig.tight_layout(rect=[0, 0.07, 1, 0.93])
    fig.savefig(out_dir / "tsp_benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P01 V2 complete: HK N=14 med={hk_med_ms:.2f} ms")


if __name__ == "__main__":
    main()
