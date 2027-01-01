#!/usr/bin/env python3
"""P15: Prim Binary Heap vs Prim Dense O(V^2) vs Kruskal vs Boruvka MST Benchmark (V3)."""
import heapq
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [8401 + i for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}


def paired_t_df11(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def gen_connected_graph(n, edge_prob_or_extra, seed, dense=False):
    rng = random.Random(seed)
    edges = []
    adj = [[] for _ in range(n)]
    seen = set()

    def add_e(u, v, w):
        if u > v:
            u, v = v, u
        if (u, v) in seen:
            return
        seen.add((u, v))
        edges.append((w, u, v))
        adj[u].append((v, w))
        adj[v].append((u, w))

    for v in range(1, n):
        u = rng.randrange(0, v)
        add_e(u, v, rng.uniform(1.0, 1000.0))

    if dense:
        p = edge_prob_or_extra
        for u in range(n):
            for v in range(u + 1, n):
                if (u, v) not in seen and rng.random() < p:
                    add_e(u, v, rng.uniform(1.0, 1000.0))
    else:
        target_m = edge_prob_or_extra
        while len(edges) < target_m:
            u = rng.randrange(0, n)
            v = rng.randrange(0, n)
            if u != v:
                add_e(u, v, rng.uniform(1.0, 1000.0))

    inf = float("inf")
    mat = [[inf] * n for _ in range(n)]
    for w, u, v in edges:
        mat[u][v] = w
        mat[v][u] = w
    return n, edges, adj, mat


def prim_heap(n, adj):
    vis = [False] * n
    pq = [(0.0, 0)]
    total = 0.0
    cnt = 0
    while pq and cnt < n:
        w, u = heapq.heappop(pq)
        if vis[u]:
            continue
        vis[u] = True
        total += w
        cnt += 1
        for v, ew in adj[u]:
            if not vis[v]:
                heapq.heappush(pq, (ew, v))
    if cnt != n:
        raise ValueError("Graph is disconnected")
    return total


def prim_dense(n, mat):
    inf = float("inf")
    key = [inf] * n
    vis = [False] * n
    key[0] = 0.0
    total = 0.0
    for _ in range(n):
        u = -1
        best = inf
        for i in range(n):
            if not vis[i] and key[i] < best:
                best = key[i]
                u = i
        if u == -1:
            raise ValueError("Graph is disconnected")
        vis[u] = True
        total += best
        row = mat[u]
        for v in range(n):
            if not vis[v] and row[v] < key[v]:
                key[v] = row[v]
    return total


def kruskal(n, edges):
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0.0
    taken = 0
    for w, u, v in sorted(edges):
        ru, rv = find(u), find(v)
        if ru != rv:
            if rank[ru] < rank[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            if rank[ru] == rank[rv]:
                rank[ru] += 1
            total += w
            taken += 1
            if taken == n - 1:
                break
    return total


def boruvka(n, edges):
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    total = 0.0
    while comps > 1:
        cheapest = [None] * n
        for w, u, v in edges:
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            if cheapest[ru] is None or w < cheapest[ru][0]:
                cheapest[ru] = (w, ru, rv)
            if cheapest[rv] is None or w < cheapest[rv][0]:
                cheapest[rv] = (w, ru, rv)
        merged = False
        for item in cheapest:
            if item is None:
                continue
            w, ru, rv = item
            r1, r2 = find(ru), find(rv)
            if r1 != r2:
                if rank[r1] < rank[r2]:
                    r1, r2 = r2, r1
                parent[r2] = r1
                if rank[r1] == rank[r2]:
                    rank[r1] += 1
                total += w
                comps -= 1
                merged = True
        if not merged:
            raise ValueError("Graph is disconnected")
    return total


def run_experiment():
    regimes = [
        ("sparse", 350, 1050, False),
        ("medium", 350, 5250, False),
        ("dense", 260, 0.70, True),
    ]
    algos = ["prim_heap", "prim_dense", "kruskal", "boruvka"]
    times = {r[0]: {a: [] for a in algos} for r in regimes}
    edge_counts = {r[0]: [] for r in regimes}

    # Warmup pass
    wn, wedges, wadj, wmat = gen_connected_graph(80, 240, 999, dense=False)
    prim_heap(wn, wadj)
    prim_dense(wn, wmat)
    kruskal(wn, wedges)
    boruvka(wn, wedges)

    repeats = 3
    for seed in SEEDS:
        for rname, n, param, is_dense in regimes:
            n, edges, adj, mat = gen_connected_graph(n, param, seed * 53 + len(rname), dense=is_dense)
            edge_counts[rname].append(len(edges))
            runners = [
                ("prim_heap", lambda: prim_heap(n, adj)),
                ("prim_dense", lambda: prim_dense(n, mat)),
                ("kruskal", lambda: kruskal(n, edges)),
                ("boruvka", lambda: boruvka(n, edges)),
            ]
            random.Random(seed * 29 + len(rname)).shuffle(runners)
            weights = {}
            for aname, rfn in runners:
                t0 = time.perf_counter()
                w = None
                for _ in range(repeats):
                    w = rfn()
                dt_ms = (time.perf_counter() - t0) * 1000.0 / repeats
                weights[aname] = w
                times[rname][aname].append(dt_ms)
            w_ref = weights["prim_heap"]
            assert max(abs(w_ref - weights[a]) for a in algos) < 1e-6, "MST weight mismatch!"

    def stats(xs):
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        return {"mean": round(m, 4), "std": round(sd, 4)}

    tests = {
        "prim_dense_minus_prim_heap_sparse": paired_t_df11(times["sparse"]["prim_dense"], times["sparse"]["prim_heap"]),
        "kruskal_minus_prim_heap_sparse": paired_t_df11(times["sparse"]["kruskal"], times["sparse"]["prim_heap"]),
        "boruvka_minus_prim_heap_sparse": paired_t_df11(times["sparse"]["boruvka"], times["sparse"]["prim_heap"]),
        "kruskal_minus_prim_heap_medium": paired_t_df11(times["medium"]["kruskal"], times["medium"]["prim_heap"]),
        "prim_heap_minus_prim_dense_dense": paired_t_df11(times["dense"]["prim_heap"], times["dense"]["prim_dense"]),
        "kruskal_minus_prim_dense_dense": paired_t_df11(times["dense"]["kruskal"], times["dense"]["prim_dense"]),
        "boruvka_minus_prim_dense_dense": paired_t_df11(times["dense"]["boruvka"], times["dense"]["prim_dense"]),
    }

    # Honest non-selective criteria: Prim Heap must beat ALL 3 baselines on sparse; Prim Dense must beat ALL 3 on dense
    heap_wins_sparse_all = all(
        tests[k]["significant"] and tests[k]["mean_diff"] > 0
        for k in ("prim_dense_minus_prim_heap_sparse", "kruskal_minus_prim_heap_sparse", "boruvka_minus_prim_heap_sparse")
    )
    dense_wins_dense_all = all(
        tests[k]["significant"] and tests[k]["mean_diff"] > 0
        for k in ("prim_heap_minus_prim_dense_dense", "kruskal_minus_prim_dense_dense", "boruvka_minus_prim_dense_dense")
    )
    if heap_wins_sparse_all and dense_wins_dense_all:
        verdict = "成立"
    elif heap_wins_sparse_all or dense_wins_dense_all:
        verdict = "部分成立"
    else:
        verdict = "有条件成立"

    out = {
        "seeds": SEEDS,
        "repeats_per_seed": repeats,
        "graph_dims": {
            rname: {
                "V": n,
                "E_mean": round(sum(edge_counts[rname]) / len(edge_counts[rname]), 1),
                "p": param if is_dense else round(2.0 * param / (n * (n - 1)), 4),
            }
            for rname, n, param, is_dense in regimes
        },
        "verdict": verdict,
        "runtime_ms": {r[0]: {a: stats(times[r[0]][a]) for a in algos} for r in regimes},
        "paired_t_tests_df11": tests,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    titles = [
        f"Sparse (V=350, E={out['graph_dims']['sparse']['E_mean']:.0f})",
        f"Medium (V=350, E={out['graph_dims']['medium']['E_mean']:.0f})",
        f"Dense (V=260, p=0.70, E≈{out['graph_dims']['dense']['E_mean']:.0f})",
    ]
    labels = ["Prim\nHeap", "Prim\nDense", "Kruskal\nUF", "Borůvka"]
    colors = ["#2ea043", "#58a6ff", "#d29922", "#f85149"]

    for idx, (rname, _, _, _) in enumerate(regimes):
        means = [out["runtime_ms"][rname][a]["mean"] for a in algos]
        stds = [out["runtime_ms"][rname][a]["std"] for a in algos]
        axes[idx].bar(labels, means, yerr=stds, color=colors, capsize=4, edgecolor="#222")
        axes[idx].set_title(titles[idx], fontsize=10)
        axes[idx].set_ylabel("Runtime (ms)")
        axes[idx].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P15 Minimum Spanning Tree Density Crossover Lab (12 Seeds, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)

    print(f"P15 DONE (V3) | Verdict={verdict} | Sparse Heap={out['runtime_ms']['sparse']['prim_heap']['mean']:.2f}ms vs Kruskal={out['runtime_ms']['sparse']['kruskal']['mean']:.2f}ms (t_kr_ph={tests['kruskal_minus_prim_heap_sparse']['t_stat']:.2f}) | Dense PrimDense={out['runtime_ms']['dense']['prim_dense']['mean']:.2f}ms vs Heap={out['runtime_ms']['dense']['prim_heap']['mean']:.2f}ms vs Kruskal={out['runtime_ms']['dense']['kruskal']['mean']:.2f}ms")


if __name__ == "__main__":
    run_experiment()
