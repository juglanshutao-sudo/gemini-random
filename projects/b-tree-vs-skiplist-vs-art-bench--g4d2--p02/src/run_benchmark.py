"""Ordered Index Benchmark: B+Tree vs SkipList vs ART across Sequential, Random, and Zipfian workloads."""
from __future__ import annotations
import csv
import json
import pathlib
import random
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from indexes import BPlusTree, SkipList, AdaptiveRadixTree

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_all():
    N = 6000
    Q = 2000
    rng = random.Random(2026)
    workloads = {
        "sequential": list(range(N)),
        "random_sparse": rng.sample(range(1, 10**8), N),
        "clustered_prefix": [((i // 32) << 16) + (i % 32) for i in range(N)],
    }
    rows = []
    for wname, keys in workloads.items():
        sorted_keys = sorted(keys)
        point_queries = [keys[rng.randrange(N)] for _ in range(Q)]
        range_queries = []
        for _ in range(200):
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

            idx.comparisons = 0
            t0 = time.perf_counter()
            hits = 0
            for qk in point_queries:
                if idx.get(qk) is not None:
                    hits += 1
            point_us = (time.perf_counter() - t0) * 1e6 / Q
            point_cmps = idx.comparisons / Q

            idx.comparisons = 0
            t0 = time.perf_counter()
            total_scanned = 0
            for lo, hi in range_queries:
                total_scanned += len(idx.range_scan(lo, hi))
            range_us = (time.perf_counter() - t0) * 1e6 / len(range_queries)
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
                "point_us": round(point_us, 3),
                "point_cmps": round(point_cmps, 2),
                "range50_us": round(range_us, 2),
                "range50_cmps": round(range_cmps, 2),
                "est_bytes_per_key": round(est_bpk, 1),
            })

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.5), dpi=140)
    wnames = list(workloads.keys())
    inames = ["B+Tree(32)", "SkipList", "ART(Adaptive)"]
    colors = ["#2563eb", "#ea580c", "#16a34a"]
    x = np.arange(len(wnames))
    w = 0.25

    for i, iname in enumerate(inames):
        vals = [next(r["point_cmps"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[0].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[0].set_ylabel("Avg Key/Byte Comparisons per Lookup")
    axes[0].set_title("Point Lookup Algorithmic Cost")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    for i, iname in enumerate(inames):
        vals = [next(r["range50_us"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[1].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[1].set_ylabel("Latency (us / 50-key range scan)")
    axes[1].set_title("Range Scan Latency (Lower Better)")
    axes[1].grid(axis="y", alpha=0.3)

    for i, iname in enumerate(inames):
        vals = [next(r["est_bytes_per_key"] for r in rows if r["workload"] == wn and r["index"] == iname) for wn in wnames]
        axes[2].bar(x + (i - 1) * w, vals, width=w, label=iname, color=colors[i])
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(["Sequential", "Random\nSparse", "Clustered\nPrefix"], fontsize=9)
    axes[2].set_ylabel("Estimated Structural Bytes / Key")
    axes[2].set_title("Memory Footprint Model (Lower Better)")
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle("Ordered Index Benchmark: B+Tree vs SkipList vs Adaptive Radix Tree (N=6,000)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "index_bench.png")
    plt.close(fig)
    print("P02 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
