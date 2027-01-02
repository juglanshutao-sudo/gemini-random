#!/usr/bin/env python3
"""
Exploratory R&D Lab P11:
Eytzinger (BFS) Layout vs Sorted Binary Search vs 16-way B-Tree vs Branchless Binary Search.

Evaluates 12-seed reproducible query workloads across N in {1023, 8191, 65535}:
- Simulated 64-byte cache-line misses (direct-mapped / 8-way LRU L1 32KB cache model)
- Pure-Python lookup latency (us/query) + C-implemented stdlib bisect reference
- Paired t-test (df=11, t_crit=2.201, alpha=0.05) and honest falsifiable verdict.
"""

from __future__ import annotations

import bisect
import json
import math
import random
import statistics
import time
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(101, 113))  # 12 seeds
SIZES = [1023, 8191, 65535]
N_QUERIES = 1500
T_CRIT_11 = 2.201


def build_eytzinger(sorted_arr: List[int]) -> List[int]:
    """Build 1-indexed Eytzinger (BFS) layout of a sorted array."""
    n = len(sorted_arr)
    eytz = [0] * (n + 1)
    idx = 0

    def fill(k: int) -> None:
        nonlocal idx
        if k <= n:
            fill(2 * k)
            eytz[k] = sorted_arr[idx]
            idx += 1
            fill(2 * k + 1)

    fill(1)
    return eytz


def build_btree16(sorted_arr: List[int], block_size: int = 16) -> Tuple[List[List[int]], int]:
    """Build a static implicit B-tree with block_size keys per node (B+1 children)."""
    # Simple 2-level or multi-level static B-tree stored as contiguous blocks of 16 ints (128B = 2 cache lines)
    n = len(sorted_arr)
    blocks: List[List[int]] = []
    # Build bottom-up static search tree: leaves hold sorted slices; internal nodes hold max keys
    # For clean general lookup, construct recursive implicit B-tree array
    B = block_size
    tree: List[List[int]] = []

    def build_node(lo: int, hi: int) -> int:
        length = hi - lo
        node_id = len(tree)
        tree.append([])
        if length <= B:
            tree[node_id] = sorted_arr[lo:hi]
            return node_id
        # Partition into B+1 subtrees separated by B pivot keys
        step = (length + 1) / (B + 1)
        pivots: List[int] = []
        children: List[int] = []
        prev = lo
        for i in range(1, B + 1):
            p = lo + int(round(i * step)) - 1
            p = max(prev, min(hi - 1, p))
            children.append(build_node(prev, p))
            pivots.append(sorted_arr[p])
            prev = p + 1
        children.append(build_node(prev, hi))
        # Store [pivots..., -1, children...]
        tree[node_id] = pivots + [-1] + children
        return node_id

    root_id = build_node(0, n)
    return tree, root_id


def search_sorted_binary(arr: List[int], x: int) -> Tuple[int, List[int]]:
    lo, hi = 0, len(arr)
    trace: List[int] = []
    while lo < hi:
        mid = (lo + hi) >> 1
        trace.append(mid)
        if arr[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo, trace


def search_branchless_binary(arr: List[int], x: int) -> Tuple[int, List[int]]:
    base = 0
    length = len(arr)
    trace: List[int] = []
    while length > 1:
        half = length >> 1
        mid = base + half
        trace.append(mid)
        base = mid if arr[mid] <= x else base
        length -= half
    trace.append(base)
    if arr[base] < x:
        base += 1
    return base, trace


def search_eytzinger(eytz: List[int], x: int) -> Tuple[int, List[int]]:
    n = len(eytz) - 1
    k = 1
    trace: List[int] = []
    while k <= n:
        trace.append(k)
        k = (2 * k) + (1 if eytz[k] < x else 0)
    # Recover lower_bound index in Eytzinger array: k >>= ffs(~k)
    j = k >> ((~k & (k + 1)).bit_length())
    return j, trace


def search_btree16(tree: List[List[int]], root_id: int, x: int) -> Tuple[int, List[int]]:
    nid = root_id
    best = -1
    trace: List[int] = []
    while True:
        node = tree[nid]
        # Each 16-int node spans two 64-byte cache lines (8 ints per line)
        trace.append(nid * 16)
        trace.append(nid * 16 + 8)
        if -1 not in node:
            # Leaf scan
            for val in node:
                if val >= x:
                    return val, trace
            return best, trace
        sep = node.index(-1)
        pivots = node[:sep]
        children = node[sep + 1 :]
        pos = 0
        while pos < sep and pivots[pos] < x:
            pos += 1
        if pos < sep and pivots[pos] == x:
            return x, trace
        if pos < sep:
            best = pivots[pos]
        nid = children[pos]


# Fast timing-only versions (no trace list allocation)
def time_sorted_binary(arr: List[int], queries: List[int]) -> float:
    n = len(arr)
    t0 = time.perf_counter()
    acc = 0
    for x in queries:
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) >> 1
            if arr[mid] < x:
                lo = mid + 1
            else:
                hi = mid
        acc += lo
    t1 = time.perf_counter()
    assert acc >= 0
    return (t1 - t0) * 1e6 / len(queries)


def time_branchless_binary(arr: List[int], queries: List[int]) -> float:
    n = len(arr)
    t0 = time.perf_counter()
    acc = 0
    for x in queries:
        base = 0
        length = n
        while length > 1:
            half = length >> 1
            mid = base + half
            if arr[mid] <= x:
                base = mid
            length -= half
        if arr[base] < x:
            base += 1
        acc += base
    t1 = time.perf_counter()
    assert acc >= 0
    return (t1 - t0) * 1e6 / len(queries)


def time_eytzinger(eytz: List[int], queries: List[int]) -> float:
    n = len(eytz) - 1
    t0 = time.perf_counter()
    acc = 0
    for x in queries:
        k = 1
        while k <= n:
            k = (k << 1) + (1 if eytz[k] < x else 0)
        j = k >> ((~k & (k + 1)).bit_length())
        acc += j
    t1 = time.perf_counter()
    assert acc >= 0
    return (t1 - t0) * 1e6 / len(queries)


def time_btree16(tree: List[List[int]], root_id: int, queries: List[int]) -> float:
    t0 = time.perf_counter()
    acc = 0
    for x in queries:
        nid = root_id
        while True:
            node = tree[nid]
            # Internal nodes have length 34 (16 pivots + -1 + 17 children); leaves <= 16
            if len(node) <= 16:
                for val in node:
                    if val >= x:
                        acc += val
                        break
                break
            pos = 0
            while pos < 16 and node[pos] < x:
                pos += 1
            if pos < 16 and node[pos] == x:
                acc += x
                break
            nid = node[17 + pos]
    t1 = time.perf_counter()
    assert acc >= 0
    return (t1 - t0) * 1e6 / len(queries)


def time_stdlib_bisect(arr: List[int], queries: List[int]) -> float:
    t0 = time.perf_counter()
    acc = 0
    for x in queries:
        acc += bisect.bisect_left(arr, x)
    t1 = time.perf_counter()
    assert acc >= 0
    return (t1 - t0) * 1e6 / len(queries)


def simulate_l1_misses(traces: List[List[int]], l1_lines: int = 512, ints_per_line: int = 8) -> float:
    """
    Simulate an LRU L1 cache of 32 KB (512 cache lines x 64 bytes; 8 x 64-bit ints per line).
    Returns mean L1 cache misses per query across the workload.
    """
    cache: OrderedDict[int, None] = OrderedDict()
    misses = 0
    for tr in traces:
        for idx in tr:
            line = idx // ints_per_line
            if line in cache:
                cache.move_to_end(line)
            else:
                misses += 1
                cache[line] = None
                if len(cache) > l1_lines:
                    cache.popitem(last=False)
    return misses / len(traces)


def paired_t_stat(a: List[float], b: List[float]) -> Tuple[float, float]:
    """Paired t-test on diffs (a_i - b_i). Returns (mean_diff, t_stat)."""
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    if sd_d == 0:
        return mean_d, (float("inf") if mean_d != 0 else 0.0)
    t_val = mean_d / (sd_d / math.sqrt(len(diffs)))
    return mean_d, t_val


def run_experiment() -> dict:
    methods = ["eytzinger", "sorted_binary", "branchless_binary", "btree16", "stdlib_bisect_c"]
    results: Dict[str, dict] = {"sizes": {}, "seeds": SEEDS}

    for n in SIZES:
        size_data: Dict[str, Dict[str, List[float]]] = {
            m: {"l1_misses": [], "latency_us": []} for m in methods
        }
        for seed in SEEDS:
            rng = random.Random(seed * 1000 + n)
            arr = sorted(rng.sample(range(1, n * 20), n))
            eytz = build_eytzinger(arr)
            btree, root_id = build_btree16(arr, block_size=16)

            # Mix of 50% hit queries and 50% miss queries
            queries = [
                arr[rng.randrange(n)] if i % 2 == 0 else rng.randrange(1, n * 20)
                for i in range(N_QUERIES)
            ]

            # Correctness verification on first 200 queries (all 4 methods)
            for q in queries[:200]:
                i_sb, _ = search_sorted_binary(arr, q)
                i_bl, _ = search_branchless_binary(arr, q)
                j_ey, _ = search_eytzinger(eytz, q)
                val_bt, _ = search_btree16(btree, root_id, q)
                val_sb = arr[i_sb] if i_sb < n else -1
                val_bl = arr[i_bl] if i_bl < n else -1
                val_ey = eytz[j_ey] if j_ey > 0 else -1
                assert val_sb == val_bl == val_ey == val_bt, f"Mismatch for q={q}: {val_sb}, {val_bl}, {val_ey}, {val_bt}"

            # L1 cache-line miss traces (500 queries per seed for speed)
            tr_sb = [search_sorted_binary(arr, q)[1] for q in queries[:500]]
            tr_bl = [search_branchless_binary(arr, q)[1] for q in queries[:500]]
            tr_ey = [search_eytzinger(eytz, q)[1] for q in queries[:500]]
            tr_bt = [search_btree16(btree, root_id, q)[1] for q in queries[:500]]

            size_data["sorted_binary"]["l1_misses"].append(simulate_l1_misses(tr_sb))
            size_data["branchless_binary"]["l1_misses"].append(simulate_l1_misses(tr_bl))
            size_data["eytzinger"]["l1_misses"].append(simulate_l1_misses(tr_ey))
            size_data["btree16"]["l1_misses"].append(simulate_l1_misses(tr_bt))
            size_data["stdlib_bisect_c"]["l1_misses"].append(simulate_l1_misses(tr_sb))

            # Timing (1500 queries)
            size_data["sorted_binary"]["latency_us"].append(time_sorted_binary(arr, queries))
            size_data["branchless_binary"]["latency_us"].append(time_branchless_binary(arr, queries))
            size_data["eytzinger"]["latency_us"].append(time_eytzinger(eytz, queries))
            size_data["btree16"]["latency_us"].append(time_btree16(btree, root_id, queries))
            size_data["stdlib_bisect_c"]["latency_us"].append(time_stdlib_bisect(arr, queries))

        summary = {}
        for m in methods:
            summary[m] = {
                "l1_misses_mean": round(statistics.mean(size_data[m]["l1_misses"]), 4),
                "l1_misses_std": round(statistics.stdev(size_data[m]["l1_misses"]), 4),
                "latency_us_mean": round(statistics.mean(size_data[m]["latency_us"]), 4),
                "latency_us_std": round(statistics.stdev(size_data[m]["latency_us"]), 4),
            }
        results["sizes"][str(n)] = {"summary": summary, "raw": size_data}

    # Evaluate primary hypothesis at N=65535
    d65 = results["sizes"]["65535"]["raw"]
    ey_m = d65["eytzinger"]["l1_misses"]
    sb_m = d65["sorted_binary"]["l1_misses"]
    bt_m = d65["btree16"]["l1_misses"]
    ey_lat = d65["eytzinger"]["latency_us"]
    sb_lat = d65["sorted_binary"]["latency_us"]

    miss_red_pct = (statistics.mean(sb_m) - statistics.mean(ey_m)) / statistics.mean(sb_m) * 100.0
    _, t_miss_vs_sb = paired_t_stat(sb_m, ey_m)
    _, t_lat_vs_sb = paired_t_stat(sb_lat, ey_lat)
    _, t_miss_vs_bt = paired_t_stat(ey_m, bt_m)

    cond_cache = (miss_red_pct >= 15.0) and (abs(t_miss_vs_sb) > T_CRIT_11)
    cond_speed = (statistics.mean(ey_lat) < statistics.mean(sb_lat)) and (t_lat_vs_sb > T_CRIT_11)

    if cond_cache and cond_speed:
        verdict = "成立"
    elif cond_cache or cond_speed:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results["hypothesis_test"] = {
        "n_eval": 65535,
        "miss_reduction_pct_vs_sorted_binary": round(miss_red_pct, 2),
        "t_stat_l1_misses_sb_minus_eytz": round(t_miss_vs_sb, 3),
        "t_stat_latency_sb_minus_eytz": round(t_lat_vs_sb, 3),
        "t_stat_l1_misses_eytz_minus_btree16": round(t_miss_vs_bt, 3),
        "df": 11,
        "t_crit_alpha005": T_CRIT_11,
        "cond_cache_ge_15pct": cond_cache,
        "cond_python_speed_faster": cond_speed,
        "official_verdict": verdict,
    }
    return results


def make_plot(res: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=160)
    sizes_str = [str(s) for s in SIZES]
    x = np.arange(len(SIZES))

    # Panel 1: L1 Cache-Line Misses vs N
    ax = axes[0]
    for m, lbl, col, mk in [
        ("eytzinger", "Eytzinger (BFS)", "#2563eb", "o"),
        ("sorted_binary", "Sorted Binary", "#dc2626", "s"),
        ("branchless_binary", "Branchless Binary", "#d97706", "^"),
        ("btree16", "16-way B-Tree", "#059669", "D"),
    ]:
        ys = [res["sizes"][s]["summary"][m]["l1_misses_mean"] for s in sizes_str]
        es = [res["sizes"][s]["summary"][m]["l1_misses_std"] for s in sizes_str]
        ax.errorbar(x, ys, yerr=es, label=lbl, color=col, marker=mk, linewidth=2, capsize=3)
    ax.set_xticks(x)
    ax.set_xticklabels(sizes_str)
    ax.set_xlabel("Array Size N")
    ax.set_ylabel("L1 Cache Misses / Query (32KB LRU)")
    ax.set_title("A. Simulated 32KB L1 Cache Misses")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(fontsize=8, loc="upper left")

    # Panel 2: Pure-Python Latency at N=65535
    ax = axes[1]
    s65 = res["sizes"]["65535"]["summary"]
    m_keys = ["eytzinger", "sorted_binary", "branchless_binary", "btree16", "stdlib_bisect_c"]
    m_lbls = ["Eytzinger\n(Py)", "Sorted Bin\n(Py)", "Branchless\n(Py)", "B-Tree16\n(Py)", "bisect\n(C ref)"]
    cols = ["#2563eb", "#dc2626", "#d97706", "#059669", "#64748b"]
    means = [s65[k]["latency_us_mean"] for k in m_keys]
    stds = [s65[k]["latency_us_std"] for k in m_keys]
    bars = ax.bar(np.arange(len(m_keys)), means, yerr=stds, color=cols, capsize=4, alpha=0.9)
    for b, v, e in zip(bars, means, stds):
        ax.text(b.get_x() + b.get_width() / 2, v + e + max(means) * 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(np.arange(len(m_keys)))
    ax.set_xticklabels(m_lbls, fontsize=8)
    ax.set_ylabel("Mean Latency (us / query)")
    ax.set_title("B. Lookup Latency at N=65,535 (12 Seeds)")
    ax.set_ylim(0, max(m + s for m, s in zip(means, stds)) * 1.20)
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)

    # Panel 3: Seed-by-seed Paired Miss Reduction (N=65535)
    ax = axes[2]
    d65 = res["sizes"]["65535"]["raw"]
    diffs = [sb - ey for sb, ey in zip(d65["sorted_binary"]["l1_misses"], d65["eytzinger"]["l1_misses"])]
    ax.bar(np.arange(1, 13), diffs, color="#2563eb", alpha=0.85)
    ax.axhline(statistics.mean(diffs), color="#dc2626", linestyle="--", linewidth=1.6,
               label=f"Mean={statistics.mean(diffs):.2f} (t={res['hypothesis_test']['t_stat_l1_misses_sb_minus_eytz']:.1f})")
    ax.set_xlabel("Seed Index (1..12)")
    ax.set_ylabel("Misses Saved (Sorted - Eytzinger)")
    ax.set_title("C. Paired L1 Miss Reduction (N=65,535)")
    ax.set_xticks(range(1, 13))
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8, loc="lower right")

    v_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}.get(res["hypothesis_test"]["official_verdict"], "UNKNOWN")
    fig.suptitle(
        f"Eytzinger vs Binary/B-Tree Search (12 Seeds) — Verdict: {v_en}",
        fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    res = run_experiment()
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(res, out_dir / "benchmark_plot.png")
    ht = res["hypothesis_test"]
    s65 = res["sizes"]["65535"]["summary"]
    print(
        f"P11_DONE: verdict={ht['official_verdict']} | "
        f"L1_miss_red={ht['miss_reduction_pct_vs_sorted_binary']}% (t={ht['t_stat_l1_misses_sb_minus_eytz']}) | "
        f"eytz_lat={s65['eytzinger']['latency_us_mean']}us vs sb_lat={s65['sorted_binary']['latency_us_mean']}us | "
        f"btree16_misses={s65['btree16']['l1_misses_mean']}"
    )


if __name__ == "__main__":
    main()
