#!/usr/bin/env python3
"""12-seed reproducible benchmark: Ford-Fulkerson (DFS) vs Edmonds-Karp (BFS) vs Dinic's Max-Flow."""
from __future__ import annotations
import json, math, os, random, sys, time
from collections import deque
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.setrecursionlimit(10000)

SEEDS = [7951 + i for i in range(12)]
T_CRIT = 2.201
VERDICT_EN = {"成立": "Confirmed", "有条件成立": "Conditional", "部分成立": "Partial", "已否证": "Falsified"}

def build_graph(kind: str, seed: int) -> tuple[int, int, int, list[tuple[int, int, int]]]:
    rng = random.Random(seed)
    edges: list[tuple[int, int, int]] = []
    if kind == "dense_random":
        n = 110
        for u in range(n):
            for v in range(u + 1, n):
                if rng.random() < 0.22:
                    edges.append((u, v, rng.randint(1, 30)))
        return n, 0, n - 1, edges
    elif kind == "layered_dag":
        layers, width = 8, 18
        n = 2 + layers * width
        s, t = 0, n - 1
        for i in range(width):
            edges.append((s, 1 + i, rng.randint(8, 30)))
            edges.append((1 + (layers - 1) * width + i, t, rng.randint(8, 30)))
        for L in range(layers - 1):
            for i in range(width):
                u = 1 + L * width + i
                for j in rng.sample(range(width), 4):
                    v = 1 + (L + 1) * width + j
                    edges.append((u, v, rng.randint(1, 20)))
        return n, s, t, edges
    elif kind == "grid_mesh_14x14":
        # 2D 14x14 directed Manhattan grid flow network (classic vision/segmentation min-cut benchmark)
        H, W = 14, 14
        n = H * W
        s, t = 0, n - 1
        for r in range(H):
            for c in range(W):
                u = r * W + c
                if c + 1 < W:
                    edges.append((u, u + 1, rng.randint(2, 25)))
                if r + 1 < H:
                    edges.append((u, u + W, rng.randint(2, 25)))
                if r + 1 < H and c + 1 < W and rng.random() < 0.35:
                    edges.append((u, u + W + 1, rng.randint(1, 10)))
        return n, s, t, edges
    return 2, 0, 1, []

def make_adj(n: int, edges: list[tuple[int, int, int]]):
    adj = [[] for _ in range(n)]
    for u, v, c in edges:
        adj[u].append([v, c, len(adj[v])])
        adj[v].append([u, 0, len(adj[u]) - 1])
    return adj

def ford_fulkerson_dfs(n: int, s: int, t: int, edges: list[tuple[int, int, int]]) -> tuple[int, int]:
    adj = make_adj(n, edges)
    flow = 0
    augs = 0
    while True:
        visited = [False] * n
        def dfs(u: int, pushed: int) -> int:
            if u == t:
                return pushed
            visited[u] = True
            for edge in adj[u]:
                v, cap, rev = edge
                if cap > 0 and not visited[v]:
                    tr = dfs(v, min(pushed, cap))
                    if tr > 0:
                        edge[1] -= tr
                        adj[v][rev][1] += tr
                        return tr
            return 0
        pushed = dfs(s, 10**9)
        if pushed == 0:
            break
        flow += pushed
        augs += 1
    return flow, augs

def edmonds_karp_bfs(n: int, s: int, t: int, edges: list[tuple[int, int, int]]) -> tuple[int, int]:
    adj = make_adj(n, edges)
    flow = 0
    augs = 0
    while True:
        parent = [None] * n
        visited = [False] * n
        q = deque([s])
        visited[s] = True
        while q and not visited[t]:
            u = q.popleft()
            for idx, (v, cap, _) in enumerate(adj[u]):
                if cap > 0 and not visited[v]:
                    visited[v] = True
                    parent[v] = (u, idx)
                    q.append(v)
                    if v == t:
                        break
        if not visited[t]:
            break
        push = 10**9
        v = t
        while v != s:
            u, idx = parent[v]
            push = min(push, adj[u][idx][1])
            v = u
        v = t
        while v != s:
            u, idx = parent[v]
            rev = adj[u][idx][2]
            adj[u][idx][1] -= push
            adj[v][rev][1] += push
            v = u
        flow += push
        augs += 1
    return flow, augs

def dinic_maxflow(n: int, s: int, t: int, edges: list[tuple[int, int, int]]) -> tuple[int, int]:
    adj = make_adj(n, edges)
    flow = 0
    phases = 0
    while True:
        level = [-1] * n
        level[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in adj[u]:
                if cap > 0 and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[t] < 0:
            break
        phases += 1
        it = [0] * n
        def dfs(u: int, pushed: int) -> int:
            if u == t or pushed == 0:
                return pushed
            while it[u] < len(adj[u]):
                v, cap, rev = adj[u][it[u]]
                if cap > 0 and level[v] == level[u] + 1:
                    tr = dfs(v, min(pushed, cap))
                    if tr > 0:
                        adj[u][it[u]][1] -= tr
                        adj[v][rev][1] += tr
                        return tr
                it[u] += 1
            return 0
        while True:
            pushed = dfs(s, 10**9)
            if pushed == 0:
                break
            flow += pushed
    return flow, phases

def paired_t(xs: list[float], ys: list[float]) -> tuple[float, float | None, bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var <= 1e-18:
        return m, None, True
    se = math.sqrt(var / len(diffs))
    return m, m / se, False

def main() -> None:
    workloads = ["dense_random", "layered_dag", "grid_mesh_14x14"]
    summary = {}
    for wk in workloads:
        ff_ms, ek_ms, dn_ms = [], [], []
        ff_augs, ek_augs, dn_phases = [], [], []
        for s in SEEDS:
            n, src, snk, edges = build_graph(wk, s)
            t0 = time.perf_counter(); f1, a1 = ford_fulkerson_dfs(n, src, snk, edges); ff_ms.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); f2, a2 = edmonds_karp_bfs(n, src, snk, edges); ek_ms.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); f3, a3 = dinic_maxflow(n, src, snk, edges); dn_ms.append((time.perf_counter()-t0)*1000)
            assert f1 == f2 == f3, f"MaxFlow mismatch on {wk} seed {s}: {f1} vs {f2} vs {f3}"
            ff_augs.append(a1); ek_augs.append(a2); dn_phases.append(a3)
        d_ff, t_ff, det_ff = paired_t(dn_ms, ff_ms)
        d_ek, t_ek, det_ek = paired_t(dn_ms, ek_ms)
        beats_ff = (d_ff < 0) if det_ff else (d_ff < 0 and t_ff is not None and abs(t_ff) > T_CRIT)
        beats_ek = (d_ek < 0) if det_ek else (d_ek < 0 and t_ek is not None and abs(t_ek) > T_CRIT)
        summary[wk] = {
            "ff_dfs_ms": round(sum(ff_ms)/len(ff_ms), 4),
            "edmonds_karp_ms": round(sum(ek_ms)/len(ek_ms), 4),
            "dinic_ms": round(sum(dn_ms)/len(dn_ms), 4),
            "ff_augs_mean": round(sum(ff_augs)/len(ff_augs), 2),
            "ek_augs_mean": round(sum(ek_augs)/len(ek_augs), 2),
            "dinic_phases_mean": round(sum(dn_phases)/len(dn_phases), 2),
            "t_dinic_vs_ff": None if t_ff is None else round(t_ff, 3),
            "t_dinic_vs_ek": None if t_ek is None else round(t_ek, 3),
            "dinic_faster_than_ff": beats_ff,
            "dinic_faster_than_ek": beats_ek,
        }

    wins_all = sum(1 for wk in workloads if summary[wk]["dinic_faster_than_ff"] and summary[wk]["dinic_faster_than_ek"])
    wins_any = sum(1 for wk in workloads if summary[wk]["dinic_faster_than_ff"] or summary[wk]["dinic_faster_than_ek"])
    verdict = "成立" if wins_all == 3 else ("有条件成立" if wins_all >= 2 else ("部分成立" if wins_any >= 1 else "已否证"))

    out = {"seeds": len(SEEDS), "df": 11, "t_crit": T_CRIT, "verdict": verdict, "workloads": summary}
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, ax = plt.subplots(figsize=(8.6, 4.5), dpi=140)
    x = range(len(workloads)); w = 0.25
    ax.bar([i - w for i in x], [summary[k]["ff_dfs_ms"] for k in workloads], width=w, label="Ford-Fulkerson (DFS)", color="#ef4444")
    ax.bar([i for i in x], [summary[k]["edmonds_karp_ms"] for k in workloads], width=w, label="Edmonds-Karp (BFS)", color="#f59e0b")
    ax.bar([i + w for i in x], [summary[k]["dinic_ms"] for k in workloads], width=w, label="Dinic (Level Graph)", color="#0284c7")
    ax.set_yscale("log")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["Dense Random (n=110)", "Layered DAG (n=146)", "2D Grid Mesh (14x14)"])
    ax.set_ylabel("Wall-Clock Runtime (ms, log scale, lower is better)")
    ax.set_title(f"P15: Ford-Fulkerson vs Edmonds-Karp vs Dinic (12 seeds, verdict={VERDICT_EN[verdict]})")
    ax.legend(frameon=False, ncol=3)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"))
    plt.close(fig)
    print(f"[PASS] P15 MaxFlow verdict={verdict}: " + ", ".join(
        f"{k}(FF={summary[k]['ff_dfs_ms']}ms/{summary[k]['ff_augs_mean']}aug vs EK={summary[k]['edmonds_karp_ms']}ms/{summary[k]['ek_augs_mean']}aug vs Dinic={summary[k]['dinic_ms']}ms/{summary[k]['dinic_phases_mean']}ph)"
        for k in workloads
    ))

if __name__ == "__main__":
    main()
