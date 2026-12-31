"""Run multi-seed RMQ benchmark and plot 4-panel chart."""
from __future__ import annotations
import csv
import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .rmq import LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ

ROOT = Path(__file__).resolve().parents[1]
WORKLOADS = ["Static_Uniform", "Static_ShortSpan", "Static_LongSpan", "Mixed_5pct_Update"]
METHODS = {"LinearScan": LinearRMQ, "SqrtDecomp": SqrtDecompRMQ, "SegmentTree": SegmentTreeRMQ, "SparseTable": SparseTableRMQ}
COLORS = {"LinearScan": "#7f7f7f", "SqrtDecomp": "#ff7f0e", "SegmentTree": "#1f77b4", "SparseTable": "#2ca02c"}


def _make_ops(workload: str, n: int, q: int, seed: int):
    rng = random.Random(seed)
    ops = []
    for _ in range(q):
        if workload == "Mixed_5pct_Update" and rng.random() < 0.05:
            ops.append(("U", rng.randrange(n), rng.randint(-100000, 100000)))
            continue
        if workload == "Static_ShortSpan":
            l = rng.randrange(n)
            r = min(n - 1, l + rng.randint(1, 24))
        elif workload == "Static_LongSpan":
            l = rng.randint(0, n // 4)
            r = rng.randint(3 * n // 4, n - 1)
        else:
            a, b = rng.randrange(n), rng.randrange(n)
            l, r = (a, b) if a <= b else (b, a)
        ops.append(("Q", l, r))
    return ops


def run_benchmark(n: int = 4096, q: int = 2000, seeds: int = 6) -> dict:
    rows = []
    summary = {"n": n, "q": q, "seeds": seeds, "workloads": {}, "build_ms": {}, "scaling_ms": {}}
    for wl in WORKLOADS:
        summary["workloads"][wl] = {}
        by_m = {m: [] for m in METHODS}
        for s in range(seeds):
            rng = random.Random(600 + s)
            arr = [rng.randint(-100000, 100000) for _ in range(n)]
            ops = _make_ops(wl, n, q, seed=700 + s)
            ref_ans = None
            for m, cls in METHODS.items():
                t0 = time.perf_counter()
                ds = cls(arr)
                t1 = time.perf_counter()
                ans = []
                for op in ops:
                    if op[0] == "Q":
                        ans.append(ds.query(op[1], op[2]))
                    else:
                        ds.update(op[1], op[2])
                t2 = time.perf_counter()
                if ref_ans is None:
                    ref_ans = ans
                else:
                    assert ans == ref_ans, f"RMQ mismatch in {m}"
                bms = (t1 - t0) * 1000.0
                qms = (t2 - t1) * 1000.0
                by_m[m].append((bms, qms, bms + qms))
                rows.append({"workload": wl, "seed": s, "method": m, "build_ms": bms, "query_ms": qms, "total_ms": bms + qms})
        for m in METHODS:
            bm = [t[0] for t in by_m[m]]
            qm = [t[1] for t in by_m[m]]
            tm = [t[2] for t in by_m[m]]
            summary["workloads"][wl][m] = {
                "median_build_ms": round(float(np.median(bm)), 3),
                "median_query_ms": round(float(np.median(qm)), 3),
                "median_total_ms": round(float(np.median(tm)), 3),
                "iqr_total_ms": [round(float(np.percentile(tm, 25)), 3), round(float(np.percentile(tm, 75)), 3)],
            }
    for sz in (512, 1024, 2048, 4096, 8192):
        summary["scaling_ms"][str(sz)] = {}
        arr = [random.Random(sz).randint(-10000, 10000) for _ in range(sz)]
        ops = _make_ops("Static_Uniform", sz, 1500, seed=sz + 1)
        for m, cls in METHODS.items():
            ds = cls(arr)
            t0 = time.perf_counter()
            for _, l, r in ops:
                ds.query(l, r)
            summary["scaling_ms"][str(sz)][m] = round((time.perf_counter() - t0) * 1000.0, 3)

    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    with (ROOT / "results/raw_trials.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "results/summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    plot_benchmark(summary)
    return summary


def plot_benchmark(summary: dict) -> None:
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    x = np.arange(len(WORKLOADS))
    w = 0.19
    mlist = list(METHODS.keys())

    # Panel A: Total Runtime across Workloads (log)
    ax = axes[0, 0]
    for i, m in enumerate(mlist):
        vals = [summary["workloads"][wl][m]["median_total_ms"] for wl in WORKLOADS]
        lo = [max(0.0, v - summary["workloads"][wl][m]["iqr_total_ms"][0]) for v, wl in zip(vals, WORKLOADS)]
        hi = [max(0.0, summary["workloads"][wl][m]["iqr_total_ms"][1] - v) for v, wl in zip(vals, WORKLOADS)]
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=[lo, hi], capsize=2.5, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("A. Total Runtime (Build + 2000 Ops, N=4096, log)")
    ax.set_xticks(x)
    ax.set_xticklabels(WORKLOADS, rotation=12, fontsize=9)
    ax.set_ylabel("Total Wall Time (ms)")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Query-Only Runtime (log)
    ax = axes[0, 1]
    for i, m in enumerate(mlist):
        vals = [summary["workloads"][wl][m]["median_query_ms"] for wl in WORKLOADS]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("B. Query/Update Execution Time Only (log, Lower Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(WORKLOADS, rotation=12, fontsize=9)
    ax.set_ylabel("Query+Update Time (ms)")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Static Query Scaling N=512..8192
    ax = axes[1, 0]
    sizes = [int(k) for k in summary["scaling_ms"].keys()]
    for m in mlist:
        ys = [summary["scaling_ms"][str(sz)][m] for sz in sizes]
        ax.plot(sizes, ys, marker="o", linewidth=2, color=COLORS[m], label=m)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(sizes)
    ax.set_xticklabels([str(s) for s in sizes])
    ax.xaxis.set_minor_formatter(plt.NullFormatter())
    ax.set_title("C. Static Uniform Query Time Scaling (1500 Queries)")
    ax.set_xlabel("Array Size N")
    ax.set_ylabel("Query Time (ms)")
    ax.legend(fontsize=8.5)
    ax.grid(True, which="both", alpha=0.22)

    # Panel D: Preprocessing Build Time at N=4096
    ax = axes[1, 1]
    bvals = [summary["workloads"]["Static_Uniform"][m]["median_build_ms"] for m in mlist]
    bars = ax.bar(mlist, bvals, color=[COLORS[m] for m in mlist], alpha=0.9)
    for b, v in zip(bars, bvals):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.04 + 0.02, f"{v:.2f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_ylim(0, max(bvals) * 1.22)
    ax.set_title("D. Index Construction Overhead at N=4096")
    ax.set_ylabel("Build Time (ms)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("Range Minimum Query (RMQ): LinearScan vs SqrtDecomp vs SegmentTree vs SparseTable (6 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
