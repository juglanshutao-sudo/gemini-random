#!/usr/bin/env python3
"""Exploratory R&D Lab (gem102z8--p11): Kahn FIFO vs Iterative DFS vs Lexicographic Min-Heap Topological Sort.

Falsifiable Hypothesis:
  On random DAGs (n=800, 12 seeds) across sparse (p=0.005), medium (p=0.02), and dense (p=0.06)
  regimes, Kahn's FIFO in-degree queue achieves strictly lower wall-clock runtime than Iterative
  Postorder DFS and Lexicographic Min-Heap Kahn (heapq) while preserving 100% topological order
  validity and cycle detection accuracy.

Failure Criterion:
  Paired two-sided t-test (df=11, alpha=0.05, t_crit=2.201) on per-seed wall-clock runtime.
  If Kahn FIFO fails to beat Iterative DFS across all 3 density regimes, downgrade verdict honestly.
"""

from __future__ import annotations

import heapq
import json
import math
import random
import time
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [10201 + i for i in range(12)]
T_CRIT_11 = 2.201
N_NODES = 800
REGIMES = [
    ("sparse_p005", 0.005),
    ("medium_p020", 0.020),
    ("dense_p060", 0.060),
]


def generate_dag(n: int, p: float, seed: int) -> Tuple[List[List[int]], List[int]]:
    rng = random.Random(seed)
    perm = list(range(n))
    rng.shuffle(perm)
    adj: List[List[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    # Geometric skip sampling for fast Erdos-Renyi DAG generation
    log_q = math.log(1.0 - p)
    for idx_u in range(n - 1):
        u = perm[idx_u]
        j = idx_u + 1
        while j < n:
            step = int(math.log(1.0 - rng.random()) / log_q)
            j += step
            if j < n:
                v = perm[j]
                adj[u].append(v)
                indeg[v] += 1
                j += 1
    return adj, indeg


def verify_topo_order(adj: List[List[int]], order: List[int]) -> bool:
    n = len(adj)
    if len(order) != n:
        return False
    pos = [0] * n
    for i, u in enumerate(order):
        pos[u] = i
    for u in range(n):
        pu = pos[u]
        for v in adj[u]:
            if pu >= pos[v]:
                return False
    return True


def kahn_fifo(adj: List[List[int]]) -> Tuple[List[int], int]:
    n = len(adj)
    indeg = [0] * n
    ops = 0
    for u in range(n):
        for v in adj[u]:
            indeg[v] += 1
            ops += 1
    q = deque(u for u in range(n) if indeg[u] == 0)
    order: List[int] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            ops += 1
            if indeg[v] == 0:
                q.append(v)
    return (order if len(order) == n else []), ops


def kahn_minheap(adj: List[List[int]]) -> Tuple[List[int], int]:
    n = len(adj)
    indeg = [0] * n
    ops = 0
    for u in range(n):
        for v in adj[u]:
            indeg[v] += 1
            ops += 1
    heap = [u for u in range(n) if indeg[u] == 0]
    heapq.heapify(heap)
    order: List[int] = []
    while heap:
        u = heapq.heappop(heap)
        ops += 1
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            ops += 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)
                ops += 1
    return (order if len(order) == n else []), ops


def iterative_dfs_topo(adj: List[List[int]]) -> Tuple[List[int], int]:
    n = len(adj)
    state = [0] * n  # 0=unvisited, 1=visiting, 2=done
    order: List[int] = []
    ops = 0
    for start in range(n):
        if state[start] != 0:
            continue
        stack = [(start, 0)]
        state[start] = 1
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                ops += 1
                sv = state[v]
                if sv == 1:
                    return [], ops  # cycle detected
                if sv == 0:
                    state[v] = 1
                    stack.append((v, 0))
            else:
                state[u] = 2
                order.append(u)
                stack.pop()
    order.reverse()
    return order, ops


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, object]:
    """Paired two-sided t-test on (a - b). Negative mean_diff means a < b (a faster)."""
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {
            "mean_diff": round(mean_d, 6),
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else None,
            "significant": abs(mean_d) > 1e-18,
            "deterministic": True,
        }
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {
        "mean_diff": round(mean_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": abs(t_stat) > T_CRIT_11,
        "deterministic": False,
    }


def run_experiment() -> Dict[str, object]:
    results: Dict[str, object] = {
        "project": "kahn-topo-vs-dfs-heap-dag-lab--gem102z8--p11",
        "n_nodes": N_NODES,
        "seeds": SEEDS,
        "regimes": {},
        "cycle_detection_pass": True,
    }

    # Verify cycle detection on cyclic graphs across all 12 seeds
    for s in SEEDS:
        adj_c, _ = generate_dag(80, 0.05, s)
        # Inject guaranteed 2-cycle by reversing an existing directed edge
        order0, _ = kahn_fifo(adj_c)
        assert verify_topo_order(adj_c, order0)
        u_edge = next(u for u in range(len(adj_c)) if adj_c[u])
        v_edge = adj_c[u_edge][0]
        adj_c[v_edge].append(u_edge)
        assert kahn_fifo(adj_c)[0] == []
        assert kahn_minheap(adj_c)[0] == []
        assert iterative_dfs_topo(adj_c)[0] == []

    kahn_beats_dfs_all = True
    kahn_beats_heap_all = True
    kahn_beats_dfs_any = False

    for name, p in REGIMES:
        times = {"kahn_fifo": [], "iterative_dfs": [], "kahn_minheap": []}
        ops_map = {"kahn_fifo": [], "iterative_dfs": [], "kahn_minheap": []}
        edges_counts = []

        for s in SEEDS:
            adj, _ = generate_dag(N_NODES, p, s)
            edges_counts.append(sum(len(row) for row in adj))

            # Repeat 5x per seed to reduce timer jitter
            reps = 5
            for algo_name, fn in [
                ("kahn_fifo", kahn_fifo),
                ("iterative_dfs", iterative_dfs_topo),
                ("kahn_minheap", kahn_minheap),
            ]:
                t0 = time.perf_counter()
                last_order: List[int] = []
                last_ops = 0
                for _ in range(reps):
                    last_order, last_ops = fn(adj)
                dt_ms = (time.perf_counter() - t0) * 1000.0 / reps
                assert verify_topo_order(adj, last_order), f"Invalid topo order for {algo_name} seed={s}"
                times[algo_name].append(dt_ms)
                ops_map[algo_name].append(last_ops)

        t_vs_dfs = paired_t_test(times["kahn_fifo"], times["iterative_dfs"])
        t_vs_heap = paired_t_test(times["kahn_fifo"], times["kahn_minheap"])
        kahn_faster_dfs = bool(t_vs_dfs["significant"] and t_vs_dfs["mean_diff"] < 0)
        kahn_faster_heap = bool(t_vs_heap["significant"] and t_vs_heap["mean_diff"] < 0)
        if not kahn_faster_dfs:
            kahn_beats_dfs_all = False
        else:
            kahn_beats_dfs_any = True
        if not kahn_faster_heap:
            kahn_beats_heap_all = False

        results["regimes"][name] = {
            "p": p,
            "mean_edges": round(sum(edges_counts) / len(edges_counts), 1),
            "runtime_ms": {
                k: {
                    "mean": round(float(np.mean(v)), 4),
                    "std": round(float(np.std(v, ddof=1)), 4),
                }
                for k, v in times.items()
            },
            "work_ops_mean": {k: round(float(np.mean(v)), 1) for k, v in ops_map.items()},
            "paired_t_kahn_vs_dfs": t_vs_dfs,
            "paired_t_kahn_vs_heap": t_vs_heap,
            "kahn_significantly_faster_than_dfs": kahn_faster_dfs,
            "kahn_significantly_faster_than_heap": kahn_faster_heap,
        }

    if kahn_beats_dfs_all and kahn_beats_heap_all:
        verdict = "成立"
        summary = "Kahn FIFO is significantly faster than both Iterative DFS and Min-Heap Kahn across all 3 DAG density regimes (df=11, p<0.05)."
    elif kahn_beats_dfs_any or kahn_beats_heap_all:
        verdict = "有条件成立" if kahn_beats_dfs_any else "部分成立"
        summary = "Kahn FIFO beats Min-Heap Kahn and/or Iterative DFS on specific density regimes, but does not uniformly dominate Iterative DFS across all densities."
    else:
        verdict = "已否证"
        summary = "Kahn FIFO did not achieve statistically significant speedups over Iterative DFS or Min-Heap Kahn."

    results["verdict"] = verdict
    results["summary"] = summary

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot 2-panel comparison figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=160)
    regime_labels = [f"Sparse\n(p=0.005, ~{int(results['regimes']['sparse_p005']['mean_edges'])} E)",
                     f"Medium\n(p=0.020, ~{int(results['regimes']['medium_p020']['mean_edges'])} E)",
                     f"Dense\n(p=0.060, ~{int(results['regimes']['dense_p060']['mean_edges'])} E)"]
    x = np.arange(len(REGIMES))
    w = 0.25
    algos = [
        ("kahn_fifo", "Kahn FIFO (deque)", "#2563eb"),
        ("iterative_dfs", "Iterative Postorder DFS", "#16a34a"),
        ("kahn_minheap", "Kahn Min-Heap (lex)", "#ea580c"),
    ]
    for idx, (key, label, color) in enumerate(algos):
        means = [results["regimes"][r]["runtime_ms"][key]["mean"] for r, _ in REGIMES]
        stds = [results["regimes"][r]["runtime_ms"][key]["std"] for r, _ in REGIMES]
        ax1.bar(x + (idx - 1) * w, means, w, yerr=stds, capsize=3, label=label, color=color, alpha=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(regime_labels, fontsize=9)
    ax1.set_ylabel("Wall-Clock Runtime (ms, 12 seeds)")
    ax1.set_title(f"DAG Topological Sort Latency (n={N_NODES})")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(frameon=True, fontsize=8.5)

    # Panel 2: Relative speedup vs Iterative DFS & work ops
    for idx, (key, label, color) in enumerate(algos):
        ops_k = [results["regimes"][r]["work_ops_mean"][key] / 1000.0 for r, _ in REGIMES]
        ax2.plot(x, ops_k, marker="o", linewidth=2.0, label=label, color=color)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Sparse (0.005)", "Medium (0.020)", "Dense (0.060)"], fontsize=9)
    ax2.set_ylabel("Measured Edge/Heap Operations (thousands)")
    en_map = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    ax2.set_title(f"Operation Count Scaling ({en_map[verdict]})")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(frameon=True, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P11_DAG_TOPO_LAB PASS | verdict={verdict}")
    for r, _ in REGIMES:
        reg = results["regimes"][r]
        rm = reg["runtime_ms"]
        print(
            f"  {r}: kahn={rm['kahn_fifo']['mean']:.3f}ms dfs={rm['iterative_dfs']['mean']:.3f}ms "
            f"heap={rm['kahn_minheap']['mean']:.3f}ms | t(kahn-dfs)={reg['paired_t_kahn_vs_dfs']['t_stat']}"
        )
    return results


if __name__ == "__main__":
    run_experiment()
