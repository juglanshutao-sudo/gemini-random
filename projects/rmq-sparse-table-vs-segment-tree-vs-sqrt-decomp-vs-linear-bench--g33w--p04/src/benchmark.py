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
STRUCTS = [
    ("LinearScan", LinearRMQ),
    ("SqrtDecomp", SqrtDecompRMQ),
    ("SegmentTree", SegmentTreeRMQ),
    ("SparseTable", SparseTableRMQ),
]
COLORS = {
    "LinearScan": "#64748b",
    "SqrtDecomp": "#ea580c",
    "SegmentTree": "#2563eb",
    "SparseTable": "#16a34a",
}


def _gen_ops(workload: str, n: int, q: int, seed: int):
    rng = random.Random(seed)
    ops = []
    for _ in range(q):
        if workload == "Mixed_5pct_Update" and rng.random() < 0.05:
            ops.append(("u", rng.randrange(n), rng.randint(-100000, 100000)))
        else:
            if workload == "Static_ShortSpan":
                l = rng.randrange(n)
                r = min(n - 1, l + rng.randint(0, 16))
            elif workload == "Static_LongSpan":
                l = rng.randint(0, n // 4)
                r = rng.randint((3 * n) // 4, n - 1)
            else:
                a, b = rng.randrange(n), rng.randrange(n)
                l, r = (a, b) if a <= b else (b, a)
            ops.append(("q", l, r))
    return ops


def run_benchmark(n: int = 4096, q: int = 2000, seeds: int = 8) -> dict:
    results_dir = ROOT / "results"
    assets_dir = ROOT / "assets"
    results_dir.mkdir(exist_ok=True)
    assets_dir.mkdir(exist_ok=True)

    rows = []
    summary = {"n": n, "q": q, "seeds": seeds, "workloads": {}, "build_ms": {}, "scaling_ms": {}, "scaling_iqr_ms": {}}

    for wl in WORKLOADS:
        summary["workloads"][wl] = {}
        per_m = {name: [] for name, _ in STRUCTS}
        for s in range(seeds):
            rng = random.Random(500 + s)
            arr = [rng.randint(-100000, 100000) for _ in range(n)]
            ops = _gen_ops(wl, n, q, 700 + s)
            ref = SegmentTreeRMQ(arr)
            ref_ans = []
            for op in ops:
                if op[0] == "q":
                    ref_ans.append(ref.query(op[1], op[2]))
                else:
                    ref.update(op[1], op[2])

            for name, cls in STRUCTS:
                # Warmup build
                _ = cls(arr)
                tb0 = time.perf_counter()
                ds = cls(arr)
                build_ms = (time.perf_counter() - tb0) * 1000.0
                tq0 = time.perf_counter()
                ans = []
                for op in ops:
                    if op[0] == "q":
                        ans.append(ds.query(op[1], op[2]))
                    else:
                        ds.update(op[1], op[2])
                query_ms = (time.perf_counter() - tq0) * 1000.0
                assert ans == ref_ans, f"Mismatch in {name} on {wl}"
                total_ms = build_ms + query_ms
                per_m[name].append((build_ms, query_ms, total_ms))
                rows.append({
                    "experiment": "workload",
                    "workload": wl,
                    "n": n,
                    "seed": s,
                    "method": name,
                    "build_ms": f"{build_ms:.4f}",
                    "query_ms": f"{query_ms:.4f}",
                    "total_ms": f"{total_ms:.4f}",
                })

        for name, _ in STRUCTS:
            vals = per_m[name]
            bs = [v[0] for v in vals]
            qs = [v[1] for v in vals]
            ts = [v[2] for v in vals]
            summary["workloads"][wl][name] = {
                "median_build_ms": round(float(np.median(bs)), 4),
                "iqr_build_ms": [round(float(np.percentile(bs, 25)), 4), round(float(np.percentile(bs, 75)), 4)],
                "median_query_ms": round(float(np.median(qs)), 4),
                "iqr_query_ms": [round(float(np.percentile(qs, 25)), 4), round(float(np.percentile(qs, 75)), 4)],
                "median_total_ms": round(float(np.median(ts)), 4),
                "iqr_total_ms": [round(float(np.percentile(ts, 25)), 4), round(float(np.percentile(ts, 75)), 4)],
            }
            if wl == "Static_Uniform":
                summary["build_ms"][name] = {
                    "median_ms": round(float(np.median(bs)), 4),
                    "iqr_ms": [round(float(np.percentile(bs, 25)), 4), round(float(np.percentile(bs, 75)), 4)],
                }

    # Replicated multi-seed scaling sweep (seeds=8 + warmup + correctness assertions)
    ns = [512, 1024, 2048, 4096, 8192]
    for nv in ns:
        summary["scaling_ms"][str(nv)] = {}
        summary["scaling_iqr_ms"][str(nv)] = {}
        per_m = {name: [] for name, _ in STRUCTS}
        for s in range(seeds):
            rng = random.Random(900 + s)
            arr = [rng.randint(-100000, 100000) for _ in range(nv)]
            ops = _gen_ops("Static_Uniform", nv, 1500, 1100 + s)
            ref = SegmentTreeRMQ(arr)
            ref_ans = [ref.query(op[1], op[2]) for op in ops]
            for name, cls in STRUCTS:
                ds = cls(arr)
                # Warmup queries
                for op in ops[:32]:
                    ds.query(op[1], op[2])
                t0 = time.perf_counter()
                ans = [ds.query(op[1], op[2]) for op in ops]
                qms = (time.perf_counter() - t0) * 1000.0
                assert ans == ref_ans, f"Scaling mismatch {name} N={nv}"
                per_m[name].append(qms)
                rows.append({
                    "experiment": "scaling",
                    "workload": "Static_Uniform",
                    "n": nv,
                    "seed": s,
                    "method": name,
                    "build_ms": "0.0000",
                    "query_ms": f"{qms:.4f}",
                    "total_ms": f"{qms:.4f}",
                })
        for name, _ in STRUCTS:
            qs = per_m[name]
            summary["scaling_ms"][str(nv)][name] = round(float(np.median(qs)), 4)
            summary["scaling_iqr_ms"][str(nv)][name] = [
                round(float(np.percentile(qs, 25)), 4),
                round(float(np.percentile(qs, 75)), 4),
            ]

    with open(results_dir / "raw_trials.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["experiment", "workload", "n", "seed", "method", "build_ms", "query_ms", "total_ms"])
        w.writeheader()
        w.writerows(rows)

    with open(results_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, assets_dir / "benchmark.png")
    return summary


def _plot(summary: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    mnames = [s[0] for s in STRUCTS]
    x = np.arange(len(WORKLOADS))
    w = 0.19

    # Panel A: Total Time (Build + Queries) with IQR
    ax = axes[0, 0]
    for i, m in enumerate(mnames):
        meds = [summary["workloads"][wl][m]["median_total_ms"] for wl in WORKLOADS]
        lo = [max(0.0, meds[k] - summary["workloads"][WORKLOADS[k]][m]["iqr_total_ms"][0]) for k in range(len(WORKLOADS))]
        hi = [max(0.0, summary["workloads"][WORKLOADS[k]][m]["iqr_total_ms"][1] - meds[k]) for k in range(len(WORKLOADS))]
        ax.bar(x + (i - 1.5) * w, meds, w, yerr=[lo, hi], capsize=2, color=COLORS[m], alpha=0.88, label=m)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(WORKLOADS, rotation=14, fontsize=8.5)
    ax.set_ylabel("Total Time (ms, Log)")
    ax.set_title(f"A. Total Runtime (Build + {summary['q']} Ops, N={summary['n']})")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8, loc="upper left")

    # Panel B: Query/Update Time Only (with IQR, explicit ticks <10^0, callout on SparseTable rebuild)
    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        meds = [summary["workloads"][wl][m]["median_query_ms"] for wl in WORKLOADS]
        lo = [max(0.0, meds[k] - summary["workloads"][WORKLOADS[k]][m]["iqr_query_ms"][0]) for k in range(len(WORKLOADS))]
        hi = [max(0.0, summary["workloads"][WORKLOADS[k]][m]["iqr_query_ms"][1] - meds[k]) for k in range(len(WORKLOADS))]
        ax.bar(x + (i - 1.5) * w, meds, w, yerr=[lo, hi], capsize=2, color=COLORS[m], alpha=0.88, label=m)
    ax.set_yscale("log")
    ax.set_yticks([0.2, 0.5, 1, 2, 5, 10, 50, 200])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    st_mix = summary["workloads"]["Mixed_5pct_Update"]["SparseTable"]["median_query_ms"]
    ax.annotate(
        f"Full O(N log N) rebuild\n({st_mix:.0f} ms)",
        xy=(3 + 1.5 * w, st_mix),
        xytext=(1.7, st_mix * 0.6),
        arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.1),
        fontsize=7.8, color="#991b1b", fontweight="bold",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(WORKLOADS, rotation=14, fontsize=8.5)
    ax.set_ylabel("Query / Update Time (ms, Log)")
    ax.set_title("B. Query/Update Latency (Median + IQR)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8, loc="upper left")

    # Panel C: Multi-Seed Query Scaling with IQR Bands + Empirical Slopes
    ax = axes[1, 0]
    ns = np.array([int(k) for k in summary["scaling_ms"].keys()], dtype=float)
    for m in mnames:
        ys = np.array([summary["scaling_ms"][str(int(nv))][m] for nv in ns])
        q25 = np.array([summary["scaling_iqr_ms"][str(int(nv))][m][0] for nv in ns])
        q75 = np.array([summary["scaling_iqr_ms"][str(int(nv))][m][1] for nv in ns])
        slope = np.polyfit(np.log(ns), np.log(np.maximum(ys, 1e-6)), 1)[0]
        ax.plot(ns, ys, marker="o", lw=1.9, color=COLORS[m], label=f"{m} (m={slope:.2f})")
        ax.fill_between(ns, q25, q75, color=COLORS[m], alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax.set_xlabel("Array Size N (Static_Uniform, 8 Seeds)")
    ax.set_ylabel("Query Time for 1500 Queries (ms, Log)")
    ax.set_title("C. Query Time Scaling with IQR Bands")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(fontsize=7.8, loc="upper left")

    # Panel D: Build Overhead at N=4096 with IQR Error Bars
    ax = axes[1, 1]
    bx = np.arange(len(mnames))
    bvals = [summary["build_ms"][m]["median_ms"] for m in mnames]
    blo = [max(0.0, bvals[k] - summary["build_ms"][mnames[k]]["iqr_ms"][0]) for k in range(len(mnames))]
    bhi = [max(0.0, summary["build_ms"][mnames[k]]["iqr_ms"][1] - bvals[k]) for k in range(len(mnames))]
    bars = ax.bar(bx, bvals, yerr=[blo, bhi], capsize=3.5, color=[COLORS[m] for m in mnames], alpha=0.88, width=0.52)
    for bar, bv, h in zip(bars, bvals, bhi):
        ax.text(bar.get_x() + bar.get_width() / 2, bv + h + 0.04, f"{bv:.2f} ms", ha="center", fontsize=8.5)
    ax.set_xticks(bx)
    ax.set_xticklabels(mnames, fontsize=8.5)
    ax.set_ylabel("Median Build Time (ms, +IQR)")
    ax.set_title(f"D. Preprocessing Build Overhead (N={summary['n']})")
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle(
        "Range Minimum Query (RMQ): Sparse Table vs Segment Tree vs Sqrt Decomp vs Linear Scan (V2)",
        fontsize=12.5, fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    s = run_benchmark()
    print(json.dumps(s, indent=2))
