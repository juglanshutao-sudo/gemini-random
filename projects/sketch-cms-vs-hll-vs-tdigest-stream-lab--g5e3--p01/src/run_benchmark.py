"""Benchmark CMS vs CMS-CU vs SpaceSaving, HyperLogLog, and t-Digest vs Reservoir."""
from __future__ import annotations
import csv
import json
import math
import pathlib
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from stream_sketches import CountMinSketch, SpaceSaving, HyperLogLog, TDigest, ReservoirSampler

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def run():
    rng = np.random.default_rng(2026)
    n_stream = 30000

    # 1. Frequency estimation on Zipf(1.2) stream under matched memory budgets
    zipf_raw = rng.zipf(1.2, size=n_stream)
    stream = [int(min(x, 20000)) for x in zipf_raw]
    exact = Counter(stream)
    top50 = [k for k, _ in exact.most_common(50)]

    budgets_kb = [2, 4, 8, 16]
    freq_rows = []
    for kb in budgets_kb:
        b = kb * 1024
        depth = 4
        width = max(16, b // (depth * 4))
        ss_cap = max(16, b // 24)
        cms = CountMinSketch(width, depth, conservative=False)
        cms_cu = CountMinSketch(width, depth, conservative=True)
        ss = SpaceSaving(ss_cap)
        for item in stream:
            cms.update(item)
            cms_cu.update(item)
            ss.update(item)
        for name, est in [("CMS", cms), ("CMS-CU", cms_cu), ("SpaceSaving", ss)]:
            rel_errs = [abs(est.query(k) - exact[k]) / exact[k] for k in top50]
            mae = float(np.mean([abs(est.query(k) - exact[k]) for k in top50]))
            freq_rows.append({
                "task": "heavy_hitter_freq",
                "budget_kb": kb,
                "algorithm": name,
                "metric_name": "top50_mean_rel_err",
                "metric_value": round(float(np.mean(rel_errs)), 6),
                "aux_value": round(mae, 3),
            })

    # 2. HyperLogLog cardinality across precisions
    true_card = len(exact)
    hll_rows = []
    for p in [6, 8, 10, 12]:
        errs = []
        for s in range(5):
            hll = HyperLogLog(precision=p)
            offset = s * 100000
            for item in stream:
                hll.add(item + offset)
            errs.append(abs(hll.count() - true_card) / true_card)
        hll_rows.append({
            "task": "cardinality",
            "budget_kb": round((1 << p) / 1024.0, 3),
            "algorithm": f"HLL(p={p})",
            "metric_name": "mean_rel_err",
            "metric_value": round(float(np.mean(errs)), 5),
            "aux_value": round(float(np.std(errs)), 5),
        })

    # 3. Tail quantile estimation (Pareto alpha=2.2) under matched memory
    vals = (rng.pareto(2.2, size=n_stream) + 1.0).tolist()
    exact_p99 = float(np.quantile(vals, 0.99))
    exact_p999 = float(np.quantile(vals, 0.999))
    q_rows = []
    for kb in [2, 4, 8, 16]:
        b = kb * 1024
        comp = max(20.0, b / 16.0)
        res_k = max(32, b // 8)
        td = TDigest(compression=comp)
        rs = ReservoirSampler(k=res_k, seed=42 + kb)
        for v in vals:
            td.add(v)
            rs.add(v)
        for name, est in [("t-Digest", td), ("Reservoir", rs)]:
            e99 = abs(est.quantile(0.99) - exact_p99) / exact_p99
            e999 = abs(est.quantile(0.999) - exact_p999) / exact_p999
            q_rows.append({
                "task": "tail_quantile",
                "budget_kb": kb,
                "algorithm": name,
                "metric_name": "p999_rel_err",
                "metric_value": round(float(e999), 5),
                "aux_value": round(float(e99), 5),
            })

    all_rows = freq_rows + hll_rows + q_rows
    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    (OUT / "metrics.json").write_text(json.dumps({"rows": all_rows, "true_cardinality": true_card, "exact_p99": exact_p99, "exact_p999": exact_p999}, indent=2), encoding="utf-8")

    # Plot 3-panel figure
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)
    # Panel 1: Heavy hitters
    for name, color, marker in [("CMS", "#64748b", "o"), ("CMS-CU", "#2563eb", "s"), ("SpaceSaving", "#16a34a", "^")]:
        ys = [r["metric_value"] for r in freq_rows if r["algorithm"] == name]
        axes[0].plot(budgets_kb, ys, marker=marker, lw=2, color=color, label=name)
    axes[0].set_title("Zipf(1.2) Top-50 Frequency Error")
    axes[0].set_xlabel("Memory Budget (KB)")
    axes[0].set_ylabel("Mean Relative Error (Lower Better)")
    axes[0].set_yscale("log")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    # Panel 2: HLL
    hll_x = [r["algorithm"] for r in hll_rows]
    hll_y = [r["metric_value"] * 100 for r in hll_rows]
    hll_sd = [r["aux_value"] * 100 for r in hll_rows]
    axes[1].bar(hll_x, hll_y, yerr=hll_sd, capsize=4, color="#7c3aed", alpha=0.85)
    axes[1].set_title("HyperLogLog Cardinality Error (5 Seeds)")
    axes[1].set_ylabel("Relative Error (%)")
    axes[1].grid(True, axis="y", alpha=0.3)

    # Panel 3: Tail quantiles
    for name, color, marker in [("t-Digest", "#059669", "s"), ("Reservoir", "#ea580c", "o")]:
        ys = [r["metric_value"] * 100 for r in q_rows if r["algorithm"] == name]
        axes[2].plot(budgets_kb, ys, marker=marker, lw=2, color=color, label=f"{name} (p99.9)")
    axes[2].set_title("Pareto Tail Quantile (p99.9) Error")
    axes[2].set_xlabel("Memory Budget (KB)")
    axes[2].set_ylabel("Relative Error (%)")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend()

    fig.suptitle("Streaming Approximation Algorithms Under Matched Memory Budgets", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "stream_sketches_bench.png")
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    run()
