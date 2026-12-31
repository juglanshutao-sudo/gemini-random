#!/usr/bin/env python3
"""Batch 72 P15 Exploratory R&D: Johnson's APSP vs Floyd-Warshall & Repeated Bellman-Ford.
12-seed reproducible benchmark on negative-weight cycle-free graphs (V=60, d<=0.75, Python heapq)
with 100% exact all-pairs distance matrix verification and explicit negative-cycle detection.
"""
from __future__ import annotations
import heapq
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [20267261 + i for i in range(12)]
T_CRIT_DF11 = 2.201
V_NODES = 60
INF = 10**12


def gen_negative_safe_graph(v: int, density: float, rng: random.Random) -> tuple[list[list[tuple[int, int]]], list[tuple[int, int, int]]]:
    """Generate directed graph with negative edges guaranteed free of negative cycles
    by using a random node potential phi[u] and setting w(u,v) = base_pos + phi[v] - phi[u].
    """
    phi = [rng.randint(-30, 30) for _ in range(v)]
    adj: list[list[tuple[int, int]]] = [[] for _ in range(v)]
    edges: list[tuple[int, int, int]] = []
    for u in range(v):
        for w_node in range(v):
            if u == w_node:
                continue
            if rng.random() < density:
                base_pos = rng.randint(1, 25)
                weight = base_pos + phi[w_node] - phi[u]
                adj[u].append((w_node, weight))
                edges.append((u, w_node, weight))
    return adj, edges


def apsp_johnson(v: int, adj: list[list[tuple[int, int]]], edges: list[tuple[int, int, int]]) -> tuple[list[list[int]], float, int]:
    t0 = time.perf_counter()
    ops = 0
    h = [0] * v
    last_changed = False
    for _ in range(v - 1):
        changed = False
        for u, w_node, wt in edges:
            ops += 1
            if h[u] + wt < h[w_node]:
                h[w_node] = h[u] + wt
                changed = True
        last_changed = changed
        if not changed:
            break
    # Explicit V-th iteration negative-cycle detection
    if last_changed:
        for u, w_node, wt in edges:
            ops += 1
            if h[u] + wt < h[w_node]:
                raise ValueError("Negative-weight cycle detected in Johnson's APSP")

    radj = [[(wn, wt + h[u] - h[wn]) for wn, wt in adj[u]] for u in range(v)]
    dist = []
    for s in range(v):
        d = [INF] * v
        d[s] = 0
        pq = [(0, s)]
        while pq:
            du, u = heapq.heappop(pq)
            if du > d[u]:
                continue
            for wn, rwt in radj[u]:
                ops += 1
                nd = du + rwt
                if nd < d[wn]:
                    d[wn] = nd
                    heapq.heappush(pq, (nd, wn))
        row = [INF if d[t] >= INF // 2 else d[t] - h[s] + h[t] for t in range(v)]
        dist.append(row)
    ms = (time.perf_counter() - t0) * 1000.0
    return dist, ms, ops


def apsp_floyd_warshall(v: int, edges: list[tuple[int, int, int]]) -> tuple[list[list[int]], float, int]:
    t0 = time.perf_counter()
    dist = [[INF] * v for _ in range(v)]
    for i in range(v):
        dist[i][i] = 0
    for u, wn, wt in edges:
        if wt < dist[u][wn]:
            dist[u][wn] = wt
    ops = 0
    for k in range(v):
        dk = dist[k]
        for i in range(v):
            di = dist[i]
            dik = di[k]
            if dik >= INF // 2:
                ops += v
                continue
            for j in range(v):
                ops += 1
                dkj = dk[j]
                if dkj < INF // 2:
                    nd = dik + dkj
                    if nd < di[j]:
                        di[j] = nd
    ms = (time.perf_counter() - t0) * 1000.0
    return dist, ms, ops


def apsp_repeated_bf(v: int, edges: list[tuple[int, int, int]]) -> tuple[list[list[int]], float, int]:
    t0 = time.perf_counter()
    ops = 0
    dist = []
    for s in range(v):
        d = [INF] * v
        d[s] = 0
        for _ in range(v - 1):
            changed = False
            for u, wn, wt in edges:
                ops += 1
                du = d[u]
                if du < INF // 2 and du + wt < d[wn]:
                    d[wn] = du + wt
                    changed = True
            if not changed:
                break
        dist.append(d)
    ms = (time.perf_counter() - t0) * 1000.0
    return dist, ms, ops


def std_sample(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def paired_t(a: list[float], b: list[float]) -> dict:
    n = len(a)
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = [("sparse_008", 0.08), ("medium_030", 0.30), ("dense_075", 0.75)]
    algos = ["Johnson", "FloydWarshall", "RepeatedBF"]
    summary: dict[str, dict] = {}

    for rname, dens in regimes:
        ms_map = {a: [] for a in algos}
        ops_map = {a: [] for a in algos}
        neg_edges_cnt = []
        for seed in SEEDS:
            rng = random.Random(seed + int(dens * 1000))
            adj, edges = gen_negative_safe_graph(V_NODES, dens, rng)
            neg_edges_cnt.append(sum(1 for _, _, wt in edges if wt < 0))
            d_j, ms_j, ops_j = apsp_johnson(V_NODES, adj, edges)
            d_fw, ms_fw, ops_fw = apsp_floyd_warshall(V_NODES, edges)
            d_bf, ms_bf, ops_bf = apsp_repeated_bf(V_NODES, edges)
            assert d_j == d_fw == d_bf, f"APSP distance mismatch on {rname} seed={seed}"
            ms_map["Johnson"].append(ms_j)
            ms_map["FloydWarshall"].append(ms_fw)
            ms_map["RepeatedBF"].append(ms_bf)
            ops_map["Johnson"].append(ops_j)
            ops_map["FloydWarshall"].append(ops_fw)
            ops_map["RepeatedBF"].append(ops_bf)

        summary[rname] = {
            "density": dens,
            "mean_neg_edges": round(sum(neg_edges_cnt) / len(SEEDS), 1),
            "mean_ms": {a: round(sum(ms_map[a]) / len(SEEDS), 3) for a in algos},
            "std_ms": {a: round(std_sample(ms_map[a]), 3) for a in algos},
            "mean_ops": {a: round(sum(ops_map[a]) / len(SEEDS), 1) for a in algos},
            "std_ops": {a: round(std_sample(ops_map[a]), 1) for a in algos},
            "tests_ms": {
                "Johnson_vs_FloydWarshall": paired_t(ms_map["Johnson"], ms_map["FloydWarshall"]),
                "Johnson_vs_RepeatedBF": paired_t(ms_map["Johnson"], ms_map["RepeatedBF"]),
                "FloydWarshall_vs_RepeatedBF": paired_t(ms_map["FloydWarshall"], ms_map["RepeatedBF"]),
            },
            "tests_ops": {
                "Johnson_vs_FloydWarshall": paired_t(ops_map["Johnson"], ops_map["FloydWarshall"]),
                "FloydWarshall_vs_RepeatedBF": paired_t(ops_map["FloydWarshall"], ops_map["RepeatedBF"]),
            },
        }

    sparse_win = (
        summary["sparse_008"]["tests_ms"]["Johnson_vs_FloydWarshall"]["significant"]
        and summary["sparse_008"]["mean_ms"]["Johnson"] < summary["sparse_008"]["mean_ms"]["FloydWarshall"]
        and summary["sparse_008"]["tests_ms"]["Johnson_vs_RepeatedBF"]["significant"]
    )
    dense_fw_faster = summary["dense_075"]["mean_ms"]["FloydWarshall"] < summary["dense_075"]["mean_ms"]["Johnson"]
    verdict = "有条件成立" if (sparse_win and dense_fw_faster) else ("成立" if sparse_win else "部分成立")
    verdict_en = {"有条件成立": "Conditional", "成立": "Supported", "部分成立": "Partial"}[verdict]

    report = {
        "seeds": SEEDS,
        "v_nodes": V_NODES,
        "scope_boundary": "V=60, edge density d<=0.75, pure Python heapq implementation; negative-cycle check enabled in Johnson.",
        "exact_distance_matrix_match_all_seeds": True,
        "t_crit_df11": T_CRIT_DF11,
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.9), dpi=160)
    rkeys = [r[0] for r in regimes]
    rlabels = ["Sparse (d=0.08)", "Medium (d=0.30)", "Dense (d=0.75)"]
    x = list(range(len(rkeys)))
    w = 0.25
    colors = {"Johnson": "#0284c7", "FloydWarshall": "#10b981", "RepeatedBF": "#ef4444"}
    max_ms = 0.0
    for i, a in enumerate(algos):
        vs = [summary[rk]["mean_ms"][a] for rk in rkeys]
        es = [summary[rk]["std_ms"][a] for rk in rkeys]
        xs = [xi + (i - 1) * w for xi in x]
        bars = ax1.bar(xs, vs, width=w, yerr=es, capsize=2.5, label=a, color=colors[a], alpha=0.92)
        for b, v, e in zip(bars, vs, es):
            top = v + e
            if top > max_ms:
                max_ms = top
            ax1.text(b.get_x() + b.get_width() / 2, top + 0.6, f"{v:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(rlabels)
    ax1.set_ylim(0, max_ms * 1.18 + 2.0)
    ax1.set_ylabel("Mean Runtime (ms, lower is better)")
    ax1.set_title("Wall-Clock Runtime (V=60, 12 seeds)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    max_ops = 0.0
    for i, a in enumerate(algos):
        vs = [summary[rk]["mean_ops"][a] / 1000.0 for rk in rkeys]
        es = [summary[rk]["std_ops"][a] / 1000.0 for rk in rkeys]
        xs = [xi + (i - 1) * w for xi in x]
        bars = ax2.bar(xs, vs, width=w, yerr=es, capsize=2.5, label=a, color=colors[a], alpha=0.92)
        for b, v, e in zip(bars, vs, es):
            top = v + e
            if top > max_ops:
                max_ops = top
            ax2.text(b.get_x() + b.get_width() / 2, top + 10.0, f"{v:.0f}k", ha="center", va="bottom", fontsize=7.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(rlabels)
    ax2.set_ylim(0, max_ops * 1.18 + 30.0)
    ax2.set_ylabel("Relaxation / Comparison Ops (x1,000)")
    ax2.set_title("Operation Count Scaling")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=3, frameon=True, fontsize=8.8)
    fig.suptitle(f"Johnson APSP vs Floyd-Warshall & Repeated BF (V={V_NODES}, d≤0.75, Python heapq) — Verdict: {verdict_en}", fontsize=10.8, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P15 PASS | verdict={verdict}")
    for rk in rkeys:
        print(f"  {rk}: ms={summary[rk]['mean_ms']}, ops={summary[rk]['mean_ops']}")


if __name__ == "__main__":
    main()
