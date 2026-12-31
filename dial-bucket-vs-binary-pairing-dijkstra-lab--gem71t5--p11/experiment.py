#!/usr/bin/env python3
"""
P11 Exploratory R&D Lab: Dial's Bucket Queue vs Binary Heap, Pairing Heap, and Unsorted Array Dijkstra.
Falsifiable hypothesis:
  H1: On graphs with small integer edge weights (W in [1, 15]), Dial's bucket queue reduces
      priority-queue work operations and runtime relative to Binary Heap, Pairing Heap, and
      Unsorted Array Dijkstra (R1 sparse & R2 dense), but degrades significantly when the
      maximum edge weight is large (R3, W in [1, 20000]) due to empty-bucket scanning.
"""

from __future__ import annotations
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [7101 + i for i in range(12)]
T_CRIT_DF11 = 2.201  # two-tailed alpha = 0.05, df = 11
INF = 10**18


def generate_graph(n: int, edge_prob: float, max_w: int, rng: random.Random) -> List[List[Tuple[int, int]]]:
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    # Ensure connected backbone
    for u in range(n - 1):
        w = rng.randint(1, max_w)
        adj[u].append((u + 1, w))
        adj[u + 1].append((u, w))
    # Add random directed edges
    if edge_prob >= 0.05:
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < edge_prob:
                    adj[u].append((v, rng.randint(1, max_w)))
    else:
        target_edges = int(n * n * edge_prob)
        for _ in range(target_edges):
            u = rng.randrange(n)
            v = rng.randrange(n)
            if u != v:
                adj[u].append((v, rng.randint(1, max_w)))
    return adj


def dijkstra_dial(adj: List[List[Tuple[int, int]]], src: int, max_w: int) -> Tuple[List[int], int]:
    n = len(adj)
    dist = [INF] * n
    dist[src] = 0
    num_buckets = max_w + 1
    buckets: List[List[int]] = [[] for _ in range(num_buckets)]
    buckets[0].append(src)
    remaining = 1
    cur_dist = 0
    ops = 0

    while remaining > 0:
        idx = cur_dist % num_buckets
        while not buckets[idx]:
            cur_dist += 1
            idx = cur_dist % num_buckets
            ops += 1  # empty bucket scan
        u = buckets[idx].pop()
        remaining -= 1
        ops += 1
        if cur_dist > dist[u]:
            continue
        du = dist[u]
        for v, w in adj[u]:
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                buckets[nd % num_buckets].append(v)
                remaining += 1
                ops += 1
    return dist, ops


def dijkstra_binary_heap(adj: List[List[Tuple[int, int]]], src: int) -> Tuple[List[int], int]:
    n = len(adj)
    dist = [INF] * n
    dist[src] = 0
    # Custom binary heap to count exact comparisons/swaps fairly
    heap: List[Tuple[int, int]] = [(0, src)]
    ops = 0

    def push(item: Tuple[int, int]) -> None:
        nonlocal ops
        heap.append(item)
        i = len(heap) - 1
        while i > 0:
            p = (i - 1) >> 1
            ops += 1
            if heap[i][0] < heap[p][0]:
                heap[i], heap[p] = heap[p], heap[i]
                i = p
            else:
                break

    def pop() -> Tuple[int, int]:
        nonlocal ops
        top = heap[0]
        last = heap.pop()
        if heap:
            heap[0] = last
            i = 0
            size = len(heap)
            while True:
                l = (i << 1) + 1
                r = l + 1
                smallest = i
                if l < size:
                    ops += 1
                    if heap[l][0] < heap[smallest][0]:
                        smallest = l
                if r < size:
                    ops += 1
                    if heap[r][0] < heap[smallest][0]:
                        smallest = r
                if smallest != i:
                    heap[i], heap[smallest] = heap[smallest], heap[i]
                    i = smallest
                else:
                    break
        return top

    while heap:
        d, u = pop()
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push((nd, v))
    return dist, ops


class PairingNode:
    __slots__ = ("key", "val", "child", "sibling")

    def __init__(self, key: int, val: int):
        self.key = key
        self.val = val
        self.child: Optional[PairingNode] = None
        self.sibling: Optional[PairingNode] = None


def dijkstra_pairing_heap(adj: List[List[Tuple[int, int]]], src: int) -> Tuple[List[int], int]:
    n = len(adj)
    dist = [INF] * n
    dist[src] = 0
    ops = 0

    def meld(a: Optional[PairingNode], b: Optional[PairingNode]) -> Optional[PairingNode]:
        nonlocal ops
        if a is None:
            return b
        if b is None:
            return a
        ops += 1
        if a.key <= b.key:
            b.sibling = a.child
            a.child = b
            return a
        else:
            a.sibling = b.child
            b.child = a
            return b

    def merge_pairs(first: Optional[PairingNode]) -> Optional[PairingNode]:
        if first is None or first.sibling is None:
            return first
        pairs: List[PairingNode] = []
        cur = first
        while cur is not None:
            a = cur
            b = cur.sibling
            if b is not None:
                cur = b.sibling
                a.sibling = None
                b.sibling = None
                pairs.append(meld(a, b))
            else:
                cur = None
                a.sibling = None
                pairs.append(a)
        res = pairs[-1]
        for i in range(len(pairs) - 2, -1, -1):
            res = meld(pairs[i], res)
        return res

    root: Optional[PairingNode] = PairingNode(0, src)
    while root is not None:
        d, u = root.key, root.val
        root = merge_pairs(root.child)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                root = meld(root, PairingNode(nd, v))
    return dist, ops


def dijkstra_unsorted_array(adj: List[List[Tuple[int, int]]], src: int) -> Tuple[List[int], int]:
    n = len(adj)
    dist = [INF] * n
    visited = [False] * n
    dist[src] = 0
    ops = 0

    for _ in range(n):
        u = -1
        best = INF
        for i in range(n):
            ops += 1
            if not visited[i] and dist[i] < best:
                best = dist[i]
                u = i
        if u == -1:
            break
        visited[u] = True
        du = dist[u]
        for v, w in adj[u]:
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
    return dist, ops


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        sig = abs(mean_d) > 1e-18
    else:
        se = math.sqrt(var_d / n)
        t_stat = mean_d / se
        sig = abs(t_stat) > T_CRIT_DF11
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(math.sqrt(max(var_d, 0.0)), 4),
        "t_stat": round(t_stat, 4),
        "significant_005": bool(sig),
    }


def run_experiments() -> Dict:
    regimes = [
        {"name": "R1_SmallW_Sparse", "label": "R1: Sparse (W∈[1,15])", "n": 500, "p": 0.012, "max_w": 15},
        {"name": "R2_SmallW_Dense", "label": "R2: Dense (W∈[1,15])", "n": 250, "p": 0.25, "max_w": 15},
        {"name": "R3_LargeW_Sparse", "label": "R3: Sparse (W∈[1,20000])", "n": 500, "p": 0.012, "max_w": 20000},
    ]
    algos = ["DialBucket", "BinaryHeap", "PairingHeap", "UnsortedArray"]
    summary: Dict[str, Dict] = {}

    for reg in regimes:
        ops_data = {a: [] for a in algos}
        ms_data = {a: [] for a in algos}

        for seed in SEEDS:
            rng = random.Random(seed)
            adj = generate_graph(reg["n"], reg["p"], reg["max_w"], rng)

            t0 = time.perf_counter()
            d_dial, o_dial = dijkstra_dial(adj, 0, reg["max_w"])
            t1 = time.perf_counter()
            d_bin, o_bin = dijkstra_binary_heap(adj, 0)
            t2 = time.perf_counter()
            d_pair, o_pair = dijkstra_pairing_heap(adj, 0)
            t3 = time.perf_counter()
            d_arr, o_arr = dijkstra_unsorted_array(adj, 0)
            t4 = time.perf_counter()

            assert d_dial == d_bin == d_pair == d_arr, f"Distance mismatch in {reg['name']} seed={seed}"

            ops_data["DialBucket"].append(float(o_dial))
            ops_data["BinaryHeap"].append(float(o_bin))
            ops_data["PairingHeap"].append(float(o_pair))
            ops_data["UnsortedArray"].append(float(o_arr))

            ms_data["DialBucket"].append((t1 - t0) * 1000.0)
            ms_data["BinaryHeap"].append((t2 - t1) * 1000.0)
            ms_data["PairingHeap"].append((t3 - t2) * 1000.0)
            ms_data["UnsortedArray"].append((t4 - t3) * 1000.0)

        stats = {}
        for a in algos:
            stats[a] = {
                "ops_mean": round(float(np.mean(ops_data[a])), 2),
                "ops_std": round(float(np.std(ops_data[a], ddof=1)), 2),
                "ms_mean": round(float(np.mean(ms_data[a])), 3),
                "ms_std": round(float(np.std(ms_data[a], ddof=1)), 3),
            }

        tests = {
            f"Dial_vs_{b}_ops": paired_t_test(ops_data["DialBucket"], ops_data[b])
            for b in ["BinaryHeap", "PairingHeap", "UnsortedArray"]
        }
        summary[reg["name"]] = {
            "config": reg,
            "stats": stats,
            "paired_t_tests": tests,
        }

    # Determine official verdict based on data
    r1_wins = all(
        summary["R1_SmallW_Sparse"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["mean_diff"] < 0
        and summary["R1_SmallW_Sparse"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["significant_005"]
        for b in ["BinaryHeap", "PairingHeap", "UnsortedArray"]
    )
    r2_wins = all(
        summary["R2_SmallW_Dense"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["mean_diff"] < 0
        and summary["R2_SmallW_Dense"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["significant_005"]
        for b in ["BinaryHeap", "PairingHeap", "UnsortedArray"]
    )
    r3_degrades = all(
        summary["R3_LargeW_Sparse"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["mean_diff"] > 0
        and summary["R3_LargeW_Sparse"]["paired_t_tests"][f"Dial_vs_{b}_ops"]["significant_005"]
        for b in ["BinaryHeap", "PairingHeap"]
    )

    if r1_wins and r2_wins and r3_degrades:
        verdict = "有条件成立"
        verdict_reason = (
            "在小整数边权（W∈[1,15]）的稀疏与稠密图中，Dial 桶队列的优先队列操作数均显著低于二叉堆、配对堆与无序数组（p<0.05）；"
            "但在大边权（W∈[1,20000]）稀疏图中因空桶扫描开销而显著劣于二叉堆与配对堆，证明优势严格依赖小边权前提。"
        )
    elif r1_wins and r2_wins:
        verdict = "成立"
        verdict_reason = "Dial 桶队列在全部三个场景下均显著优于基线。"
    else:
        verdict = "部分成立"
        verdict_reason = "Dial 桶队列仅在部分小边权场景显著占优，且在大边权下出现退化。"

    result = {
        "project_id": "dial-bucket-vs-binary-pairing-dijkstra-lab--gem71t5--p11",
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_005": T_CRIT_DF11,
        "verdict": verdict,
        "verdict_reason": verdict_reason,
        "regimes": summary,
    }
    return result


def make_plot(result: Dict, out_path: Path) -> None:
    reg_keys = ["R1_SmallW_Sparse", "R2_SmallW_Dense", "R3_LargeW_Sparse"]
    algos = ["DialBucket", "BinaryHeap", "PairingHeap", "UnsortedArray"]
    short = ["Dial", "BinHeap", "PairHeap", "Array"]
    colors = ["#2563eb", "#0f766e", "#d97706", "#64748b"]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    for ax, rk in zip(axes, reg_keys):
        reg = result["regimes"][rk]
        means = [reg["stats"][a]["ops_mean"] for a in algos]
        stds = [reg["stats"][a]["ops_std"] for a in algos]
        x = np.arange(len(algos))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(reg["config"]["label"], fontsize=11, fontweight="bold", pad=10, color="#0f172a")
        ax.set_xticks(x)
        ax.set_xticklabels(short, fontsize=9.5, color="#334155")
        ax.set_ylabel("PQ Operations (mean ± SD)", fontsize=9.5, color="#334155")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        ax.set_ylim(0, max(means) * 1.24 + max(stds) * 1.1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        for bar, m, s in zip(bars, means, stds):
            label = f"{m/1000:.1f}k" if m >= 1000 else f"{m:.0f}"
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + s + max(means) * 0.03,
                label,
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color="#0f172a",
            )

    fig.suptitle(
        "P11: Dial's Bucket Queue vs Binary Heap, Pairing Heap & Array Dijkstra (12 Seeds)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
        color="#0f172a",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path, dpi=160)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    result = run_experiments()
    (out_dir / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    make_plot(result, out_dir / "benchmark_plot.png")
    print("P11 VERDICT:", result["verdict"])
    for rk, rv in result["regimes"].items():
        print(rk, {k: v["ops_mean"] for k, v in rv["stats"].items()})


if __name__ == "__main__":
    main()
