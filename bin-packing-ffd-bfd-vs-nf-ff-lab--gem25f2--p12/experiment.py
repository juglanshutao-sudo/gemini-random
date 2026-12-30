#!/usr/bin/env python3
"""
Exploratory Lab P12: 1D Bin Packing (Next-Fit vs First-Fit vs FFD vs BFD).
Evaluates bin count and excess ratio over continuous lower bound across 12 fixed seeds
on Uniform and Bimodal item weight distributions.
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [211 + i * 23 for i in range(12)]
N_ITEMS = 400
EPS = 1e-12


def pack_nf(items: List[float]) -> int:
    if not items:
        return 0
    bins = 1
    rem = 1.0
    for w in items:
        if w <= rem + EPS:
            rem -= w
        else:
            bins += 1
            rem = 1.0 - w
    return bins


def pack_ff(items: List[float]) -> int:
    rems: List[float] = []
    for w in items:
        placed = False
        for i, r in enumerate(rems):
            if w <= r + EPS:
                rems[i] = r - w
                placed = True
                break
        if not placed:
            rems.append(1.0 - w)
    return len(rems)


def pack_ffd(items: List[float]) -> int:
    return pack_ff(sorted(items, reverse=True))


def pack_bfd(items: List[float]) -> int:
    rems: List[float] = []
    for w in sorted(items, reverse=True):
        best_i = -1
        best_rem = 2.0
        for i, r in enumerate(rems):
            if w <= r + EPS and (r - w) < best_rem:
                best_rem = r - w
                best_i = i
        if best_i >= 0:
            rems[best_i] -= w
        else:
            rems.append(1.0 - w)
    return len(rems)


def gen_uniform(seed: int, n: int) -> List[float]:
    rng = random.Random(seed)
    return [rng.uniform(0.05, 0.75) for _ in range(n)]


def gen_bimodal(seed: int, n: int) -> List[float]:
    rng = random.Random(seed)
    items = []
    for _ in range(n // 2):
        items.append(rng.uniform(0.51, 0.72))
        items.append(rng.uniform(0.22, 0.44))
    rng.shuffle(items)
    return items


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {"NF": pack_nf, "FF": pack_ff, "FFD": pack_ffd, "BFD": pack_bfd}
    workloads = {
        "uniform": lambda s: gen_uniform(s, N_ITEMS),
        "bimodal": lambda s: gen_bimodal(s, N_ITEMS),
    }

    warm = gen_uniform(1, 50)
    for fn in algos.values():
        fn(warm)
    gc.collect()

    bins_raw: Dict[str, Dict[str, List[int]]] = {w: {a: [] for a in algos} for w in workloads}
    gap_raw: Dict[str, Dict[str, List[float]]] = {w: {a: [] for a in algos} for w in workloads}
    disc_gap_raw: Dict[str, Dict[str, List[float]]] = {w: {a: [] for a in algos} for w in workloads}
    times_raw: Dict[str, Dict[str, List[float]]] = {w: {a: [] for a in algos} for w in workloads}

    for wname, wgen in workloads.items():
        for s in SEEDS:
            items = wgen(s)
            lb = math.ceil(sum(items) - EPS)
            lb_disc = max(lb, sum(1 for w in items if w > 0.5 + EPS))
            for aname, afn in algos.items():
                t0 = time.perf_counter()
                b = afn(items)
                dt = (time.perf_counter() - t0) * 1000.0
                bins_raw[wname][aname].append(b)
                gap_raw[wname][aname].append((b - lb) / lb * 100.0)
                disc_gap_raw[wname][aname].append((b - lb_disc) / lb_disc * 100.0)
                times_raw[wname][aname].append(dt)

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in workloads:
        summary[wname] = {}
        for aname in algos:
            barr = np.array(bins_raw[wname][aname], dtype=np.float64)
            garr = np.array(gap_raw[wname][aname], dtype=np.float64)
            tarr = np.array(times_raw[wname][aname], dtype=np.float64)
            summary[wname][aname] = {
                "bins_mean": round(float(barr.mean()), 2),
                "bins_std": round(float(barr.std(ddof=1)), 2),
                "gap_over_lb_mean_pct": round(float(garr.mean()), 3),
                "gap_over_lb_std_pct": round(float(garr.std(ddof=1)), 3),
                "gap_over_discrete_lb_mean_pct": round(float(np.array(disc_gap_raw[wname][aname]).mean()), 3),
                "time_ms_mean": round(float(tarr.mean()), 3),
            }

    # Falsifiable checks:
    # H1: FFD/BFD save >=15% bins vs NF on both workloads
    h1_u = (summary["uniform"]["NF"]["bins_mean"] - summary["uniform"]["FFD"]["bins_mean"]) / summary["uniform"]["NF"]["bins_mean"] >= 0.15
    h1_b = (summary["bimodal"]["NF"]["bins_mean"] - summary["bimodal"]["FFD"]["bins_mean"]) / summary["bimodal"]["NF"]["bins_mean"] >= 0.15
    # H2: FFD/BFD achieve < 3.0% gap over continuous lower bound on both workloads
    h2_u = summary["uniform"]["FFD"]["gap_over_lb_mean_pct"] < 3.0
    h2_b = summary["bimodal"]["FFD"]["gap_over_lb_mean_pct"] < 3.0
    # H3: FFD saves >= 3.0% bins vs online FF on both workloads
    h3_u = (summary["uniform"]["FF"]["bins_mean"] - summary["uniform"]["FFD"]["bins_mean"]) / summary["uniform"]["FF"]["bins_mean"] >= 0.03
    h3_b = (summary["bimodal"]["FF"]["bins_mean"] - summary["bimodal"]["FFD"]["bins_mean"]) / summary["bimodal"]["FF"]["bins_mean"] >= 0.03

    checks = {
        "H1_ffd_vs_nf_15pct_uniform": h1_u,
        "H1_ffd_vs_nf_15pct_bimodal": h1_b,
        "H2_ffd_gap_under_3pct_uniform": h2_u,
        "H2_ffd_gap_under_3pct_bimodal": h2_b,
        "H3_ffd_vs_ff_3pct_uniform": h3_u,
        "H3_ffd_vs_ff_3pct_bimodal": h3_b,
        "BFD_matches_or_beats_FFD_uniform": summary["uniform"]["BFD"]["bins_mean"] <= summary["uniform"]["FFD"]["bins_mean"],
        "BFD_matches_or_beats_FFD_bimodal": summary["bimodal"]["BFD"]["bins_mean"] <= summary["bimodal"]["FFD"]["bins_mean"],
    }
    passed = sum(bool(v) for v in checks.values())
    if passed == len(checks):
        verdict, verdict_en = "成立", "Supported"
    elif passed >= 3:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "1D Bin Packing: NF vs FF vs FFD vs BFD",
        "seeds": SEEDS,
        "parameters": {"n_items": N_ITEMS},
        "hypothesis": "FFD/BFD reduce bins by >=15% vs NF and >=3% vs FF while keeping excess over continuous lower bound <3% on both Uniform and Bimodal streams.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["NF", "FF", "FFD", "BFD"]
    colors = ["#ef4444", "#f59e0b", "#2563eb", "#059669"]

    for ax, (wkey, wtitle) in zip(axes, [("uniform", "Uniform U(0.05, 0.75)"), ("bimodal", "Bimodal Large+Small Mix")]):
        means = [summary[wkey][n]["gap_over_lb_mean_pct"] for n in names]
        stds = [summary[wkey][n]["gap_over_lb_std_pct"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(3.0, color="#0f172a", linestyle=":", linewidth=1.2, label="3% target threshold")
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=10, fontweight="bold")
        ax.set_ylabel("Excess Bins Over Lower Bound (%)", fontsize=10)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + 8)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.legend(loc="upper right", fontsize=9)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + 0.8, f"{m:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"1D Bin Packing 12-Seed Benchmark (N={N_ITEMS}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    items = [0.6, 0.6, 0.4, 0.4]
    assert pack_nf(items) == 3
    assert pack_ff(items) == 2
    assert pack_ffd(items) == 2
    assert pack_bfd(items) == 2
    print("[PASS] P12 bin packing self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P12 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
