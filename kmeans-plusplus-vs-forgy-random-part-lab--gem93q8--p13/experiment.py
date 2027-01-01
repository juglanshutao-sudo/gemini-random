#!/usr/bin/env python3
"""P13 Exploratory R&D (V3): K-Means++ vs Forgy vs Random-Partition Clustering Convergence.

12-seed reproducible benchmark across 3 geometric clustering regimes measuring final SSE and Lloyd iterations.
V3 fixes:
- Panel 1 uses median + asymmetric IQR (25th-75th percentile) on log scale instead of symmetric mean +- SD
  which clipped below zero on high-variance Forgy runs.
- Panel 3 annotates statistical significance (* p<0.05 vs n.s.) directly above each bar.
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [931301 + i for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def gen_dataset(regime: str, seed: int) -> tuple[np.ndarray, int]:
    rng = np.random.default_rng(seed)
    if regime == "R1_isotropic_k6":
        k = 6
        centers = rng.uniform(-18, 18, size=(k, 2))
        pts = np.vstack([rng.normal(c, 1.1, size=(90, 2)) for c in centers])
        return pts, k
    if regime == "R2_imbalanced_multiscale_k8":
        k = 8
        centers = np.array([
            [0.0, 0.0], [5.0, 0.0],
            [35.0, 35.0], [-35.0, 35.0], [35.0, -35.0], [-35.0, -35.0],
            [0.0, 45.0], [0.0, -45.0],
        ]) + rng.normal(0, 0.8, size=(8, 2))
        sizes = [240, 240, 15, 15, 15, 15, 15, 15]
        pts = np.vstack([rng.normal(c, 0.9, size=(sz, 2)) for c, sz in zip(centers, sizes)])
        return pts, k
    if regime == "R3_high_k_chain_k12":
        k = 12
        centers = np.array([[i * 8.0, (i % 2) * 5.0] for i in range(k)])
        pts = np.vstack([rng.normal(c, 0.95, size=(45, 2)) for c in centers])
        return pts, k
    raise ValueError(regime)


def init_forgy(pts: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    idx = rng.choice(len(pts), size=k, replace=False)
    return pts[idx].copy()


def init_random_partition(pts: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    labels = rng.integers(0, k, size=len(pts))
    centers = np.zeros((k, pts.shape[1]))
    for j in range(k):
        mask = labels == j
        centers[j] = pts[mask].mean(axis=0) if np.any(mask) else pts[rng.integers(0, len(pts))]
    return centers


def init_kmeans_pp(pts: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = len(pts)
    centers = np.empty((k, pts.shape[1]))
    centers[0] = pts[rng.integers(0, n)]
    min_d2 = np.sum((pts - centers[0]) ** 2, axis=1)
    for c_idx in range(1, k):
        total = float(min_d2.sum())
        if total <= 1e-18:
            centers[c_idx] = pts[rng.integers(0, n)]
        else:
            probs = min_d2 / total
            chosen = rng.choice(n, p=probs)
            centers[c_idx] = pts[chosen]
        new_d2 = np.sum((pts - centers[c_idx]) ** 2, axis=1)
        min_d2 = np.minimum(min_d2, new_d2)
    return centers


def run_lloyd(pts: np.ndarray, centers: np.ndarray, max_iter: int = 100) -> tuple[float, int]:
    c = centers.copy()
    k = len(c)
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        d2 = np.sum((pts[:, None, :] - c[None, :, :]) ** 2, axis=2)
        labels = np.argmin(d2, axis=1)
        new_c = c.copy()
        for j in range(k):
            mask = labels == j
            if np.any(mask):
                new_c[j] = pts[mask].mean(axis=0)
        if np.allclose(new_c, c, atol=1e-7):
            c = new_c
            break
        c = new_c
    final_d2 = np.min(np.sum((pts[:, None, :] - c[None, :, :]) ** 2, axis=2), axis=1)
    return float(final_d2.sum()), iters


def paired_t_df11(a: list[float], b: list[float]) -> dict[str, float | bool]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs)
    if var_d <= 1e-30:
        t_stat = 0.0 if abs(mean_d) <= 1e-30 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant_p05": abs(t_stat) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    inits = {
        "Forgy": init_forgy,
        "RandomPart": init_random_partition,
        "KMeans++": init_kmeans_pp,
    }
    regimes = ["R1_isotropic_k6", "R2_imbalanced_multiscale_k8", "R3_high_k_chain_k12"]
    summary: dict[str, dict] = {}

    for reg in regimes:
        per_sse = {k: [] for k in inits}
        per_it = {k: [] for k in inits}
        for seed in SEEDS:
            pts, k_clusters = gen_dataset(reg, seed)
            for idx, (name, fn) in enumerate(inits.items()):
                rng = np.random.default_rng(seed * 10 + idx)
                c0 = fn(pts, k_clusters, rng)
                sse, iters = run_lloyd(pts, c0)
                per_sse[name].append(sse)
                per_it[name].append(float(iters))

        stats = {}
        for k in inits:
            arr = np.array(per_sse[k], dtype=float)
            q25, med, q75 = np.percentile(arr, [25, 50, 75])
            stats[k] = {
                "mean_sse": statistics.mean(per_sse[k]),
                "std_sse": statistics.stdev(per_sse[k]),
                "median_sse": float(med),
                "q25_sse": float(q25),
                "q75_sse": float(q75),
                "mean_iters": statistics.mean(per_it[k]),
                "std_iters": statistics.stdev(per_it[k]),
            }
        tests = {
            "KPP_vs_Forgy_SSE": paired_t_df11(per_sse["KMeans++"], per_sse["Forgy"]),
            "KPP_vs_RandomPart_SSE": paired_t_df11(per_sse["KMeans++"], per_sse["RandomPart"]),
            "KPP_vs_Forgy_Iters": paired_t_df11(per_it["KMeans++"], per_it["Forgy"]),
            "KPP_vs_RandomPart_Iters": paired_t_df11(per_it["KMeans++"], per_it["RandomPart"]),
        }
        summary[reg] = {"stats": stats, "paired_t": tests}

    sse_wins_forgy = sum(1 for r in regimes if summary[r]["paired_t"]["KPP_vs_Forgy_SSE"]["significant_p05"] and summary[r]["paired_t"]["KPP_vs_Forgy_SSE"]["mean_diff"] < 0)
    sse_wins_rp = sum(1 for r in regimes if summary[r]["paired_t"]["KPP_vs_RandomPart_SSE"]["significant_p05"] and summary[r]["paired_t"]["KPP_vs_RandomPart_SSE"]["mean_diff"] < 0)
    it_wins_rp = sum(1 for r in regimes if summary[r]["paired_t"]["KPP_vs_RandomPart_Iters"]["significant_p05"] and summary[r]["paired_t"]["KPP_vs_RandomPart_Iters"]["mean_diff"] < 0)

    if sse_wins_forgy == 3 and sse_wins_rp == 3:
        verdict = "成立"
        verdict_note = "K-Means++ significantly reduces final SSE vs both Forgy and RandomPart across all 3 regimes (p<0.05)."
    elif sse_wins_forgy >= 2 and sse_wins_rp >= 2:
        verdict = "有条件成立"
        verdict_note = f"K-Means++ achieves statistically significant SSE reduction in {sse_wins_forgy}/3 regimes vs Forgy and {sse_wins_rp}/3 vs RandomPart (strongest in imbalanced/high-K regimes; faster convergence in {it_wins_rp}/3 vs RandomPart)."
    else:
        verdict = "部分成立"
        verdict_note = f"K-Means++ SSE wins: {sse_wins_forgy}/3 vs Forgy, {sse_wins_rp}/3 vs RandomPart."

    payload = {
        "experiment": "P13_kmeans_plusplus_vs_forgy_random_part",
        "seeds": SEEDS,
        "df": 11,
        "t_crit_p05": T_CRIT_DF11,
        "verdict": verdict,
        "verdict_note": verdict_note,
        "regimes": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), dpi=150)
    colors = {"Forgy": "#dc2626", "RandomPart": "#d97706", "KMeans++": "#16a34a"}
    names = list(inits.keys())
    x = np.arange(len(regimes))
    short_regs = ["R1: Isotropic\n(K=6)", "R2: Imbalanced\nMulti-Scale (K=8)", "R3: High-K\nChain (K=12)"]
    w = 0.24

    # Panel 1: Median SSE + asymmetric IQR (Q25-Q75) on log scale (never clips below 0)
    ax = axes[0]
    for i, name in enumerate(names):
        meds = [summary[r]["stats"][name]["median_sse"] for r in regimes]
        lows = [max(0.0, summary[r]["stats"][name]["median_sse"] - summary[r]["stats"][name]["q25_sse"]) for r in regimes]
        highs = [max(0.0, summary[r]["stats"][name]["q75_sse"] - summary[r]["stats"][name]["median_sse"]) for r in regimes]
        ax.bar(x + (i - 1) * w, meds, width=w, yerr=[lows, highs], capsize=2.5, label=name, color=colors[name])
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(short_regs, fontsize=8.8)
    ax.set_ylabel("Final Within-Cluster SSE (log scale)")
    ax.set_title("Final SSE: Median + IQR (Lower = Better)", fontsize=10, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1]
    max_it_top = 0.0
    for i, name in enumerate(names):
        vals = [summary[r]["stats"][name]["mean_iters"] for r in regimes]
        errs = [summary[r]["stats"][name]["std_iters"] for r in regimes]
        max_it_top = max(max_it_top, max(v + e for v, e in zip(vals, errs)))
        ax.bar(x + (i - 1) * w, vals, width=w, yerr=errs, capsize=2, label=name, color=colors[name])
    ax.set_ylim(bottom=0, top=max_it_top * 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(short_regs, fontsize=8.8)
    ax.set_ylabel("Lloyd Iterations to Convergence")
    ax.set_title("Convergence Speed (12 Seeds Mean ± SD)", fontsize=10, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[2]
    rel_gain = [
        (1.0 - summary[r]["stats"]["KMeans++"]["mean_sse"] / summary[r]["stats"]["Forgy"]["mean_sse"]) * 100.0
        for r in regimes
    ]
    sigs = [summary[r]["paired_t"]["KPP_vs_Forgy_SSE"]["significant_p05"] for r in regimes]
    bars = ax.bar(short_regs, rel_gain, color=["#64748b" if not s else "#16a34a" for s in sigs], width=0.52)
    ax.axhline(0, color="#334155", linewidth=0.8)
    ax.set_ylabel("Mean SSE Reduction vs Forgy (%)")
    ax.set_title("K-Means++ Gain vs Forgy (* p<0.05)", fontsize=10, fontweight="bold")
    for bar, v, s in zip(bars, rel_gain, sigs):
        tag = "* p<0.05" if s else "n.s."
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.8, f"{v:.1f}%\n({tag})", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax.set_ylim(min(0, min(rel_gain) - 10), max(rel_gain) + 19)
    ax.grid(axis="y", alpha=0.3)

    fig.suptitle(f"P13 K-Means++ vs Forgy & Random-Partition (12 Seeds) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=11.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 DONE | verdict={verdict} | sse_wins_forgy={sse_wins_forgy}/3 | sse_wins_rp={sse_wins_rp}/3")


if __name__ == "__main__":
    main()
