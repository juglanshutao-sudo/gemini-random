"""V2 Ordered Index Benchmark: 5-repeat median latency, 50% hit/miss mix, tight-bound ART scan, clean plot legend."""
from __future__ import annotations
import csv
import json
import pathlib
import random
import statistics
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from indexes import BPlusTree, SkipList, AdaptiveRadixTree

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_all():
    N = 5000
    Q = 1500
    rng = random.Random(2026)
    workloads = {
        "sequential": list(range(N)),
        "random_sparse": rng.sample(range(1, 10**8), N),
        "clustered_prefix": [((i // 32) << 16) + (i % 32) for i in range(N)],
    }
    rows = []
    for wname, keys in workloads.items():
        sorted_keys = sorted(keys)
        # 50% hits + 50% negative lookups
        point_queries = [keys[rng.randrange(N)] for _ in range(Q // 2)] + [
            keys[rng.randrange(N)] + 100000001 for _ in range(Q // 2)
        ]
        rng.shuffle(point_queries)
        range_queries = []
        for _ in range(150):
            idx = rng.randrange(0, N - 50)
            range_queries.append((sorted_keys[idx], sorted_keys[idx + 49]))

        builders = [
            ("B+Tree(32)", lambda: BPlusTree(order=32)),
            ("SkipList", lambda: SkipList(max_level=16, seed=42)),
            ("ART(Adaptive)", lambda: AdaptiveRadixTree()),
        ]
        for name, factory in builders:
            idx = factory()
            t0 = time.perf_counter()
            for i, k in enumerate(keys):
                idx.insert(k, i)
            build_ms = (time.perf_counter() - t0) * 1000.0

            pt_times = []
            for _ in range(5):
                idx.comparisons = 0
                t0 = time.perf_counter()
                hits = sum(1 for qk in point_queries if idx.get(qk) is not None)
                pt_times.append((time.perf_counter() - t0) * 1e6 / Q)
            point_cmps = idx.comparisons / Q

            rg_times = []
            for _ in range(5):
                idx.comparisons = 0
                t0 = time.perf_counter()
                for lo, hi in range_queries:
                    idx.range_scan(lo, hi)
                rg_times.append((time.perf_counter() - t0) * 1e6 / len(range_queries))
            range_cmps = idx.comparisons / len(range_queries)

            if isinstance(idx, AdaptiveRadixTree):
                est_bpk = idx.estimated_bytes() / N
            elif isinstance(idx, BPlusTree):
                est_bpk = (idx.node_count * (32 * 16 + 32)) / N
            else:
                est_bpk = (idx.node_count * 48) / N

            rows.append({
                "workload": wname,
                "index": name,
                "n_keys": N,
                "hits": hits,
                "build_ms": round(build_ms, 2),
                "point_us_median": round(statistics.median(pt_times), 3),
                "point_cmps": round(point_cmps, 2),
                "range50_us_median": round(statistics.median(rg_times), 2),
                "range50_cmps": round(range_cmps, 2),
                "c_model_bytes_per_key": round(est_bpk, 1),
            })

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.7), dpi=140)
    wnames = list(workloads.keys())
    inames = ["B+Tree(32)", "SkipList", "ART(Adaptive)"]
    colors = ["#2563eb", "#ea580c", "#16a34a"]
    x = np.arange(len(wnames))
    w = 0.25

    for i, iname in enumerate(inames):
        vals = [next(r["point_us_median"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[0].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[0].set_ylabel("Median Latency (us / query)")
    axes[0].set_title("Point Lookup (50% Hit / 50% Miss)")
    axes[0].grid(axis="y", alpha=0.3)

    for i, iname in enumerate(inames):
        vals = [next(r["range50_us_median"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[1].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[1].set_ylabel("Median Latency (us / 50-key scan)")
    axes[1].set_title("Range Scan Latency (Tight-Bound ART)")
    axes[1].grid(axis="y", alpha=0.3)

    for i, iname in enumerate(inames):
        vals = [next(r["c_model_bytes_per_key"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[2].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[2].set_ylabel("C-Struct Model Bytes / Key")
    axes[2].set_title("Theoretical C-Struct Footprint")
    axes[2].grid(axis="y", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.96), frameon=False, fontsize=9.5)
    fig.suptitle("Ordered Index V2 Benchmark (N=5,000, 5-Repeat Medians)", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(RESULTS_DIR / "index_bench.png", bbox_inches="tight")
    plt.close(fig)
    print("P02 V2 complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
