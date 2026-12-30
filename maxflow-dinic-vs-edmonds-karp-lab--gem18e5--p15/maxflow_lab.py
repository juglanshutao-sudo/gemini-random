#!/usr/bin/env python3
"""Exploratory R&D Lab P15: Maximum Flow — Dinic vs Edmonds-Karp vs Capacity-Scaling vs DFS Ford-Fulkerson.
Preregistered Hypotheses (12 seeds):
  H1 (layered_sparse, V=180, capacities [1, 1000]): Dinic executes <= 20% of Edmonds-Karp edge scans
     and runs >= 3.0x faster in wall-clock than Edmonds-Karp.
  H2 (bipartite_unit, V=202, 100+100 unit-capacity matching): Dinic finishes in <= 12 BFS phases
     (Hopcroft-Karp O(sqrt(V)) bound) and runs >= 2.5x faster than Edmonds-Karp.
"""
import argparse, collections, json, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def _build_adj(n: int, edges: list[tuple[int, int, int]]):
    adj = [[] for _ in range(n)]
    for u, v, c in edges:
        adj[u].append([v, c, len(adj[v])])
        adj[v].append([u, 0, len(adj[u]) - 1])
    return adj

def dinic_maxflow(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> tuple[int, int, int]:
    adj = _build_adj(n, edges)
    flow = 0
    scans = 0
    phases = 0
    while True:
        level = [-1] * n
        level[s] = 0
        q = collections.deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in adj[u]:
                scans += 1
                if cap > 0 and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[t] < 0:
            break
        phases += 1
        it = [0] * n
        def dfs(u: int, pushed: int) -> int:
            nonlocal scans
            if u == t or pushed == 0:
                return pushed
            while it[u] < len(adj[u]):
                e = adj[u][it[u]]
                scans += 1
                v, cap, rev = e
                if cap > 0 and level[v] == level[u] + 1:
                    tr = dfs(v, min(pushed, cap))
                    if tr > 0:
                        e[1] -= tr
                        adj[v][rev][1] += tr
                        return tr
                it[u] += 1
            return 0
        while True:
            pushed = dfs(s, 10**18)
            if pushed == 0:
                break
            flow += pushed
    return flow, scans, phases

def edmonds_karp(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> tuple[int, int, int]:
    adj = _build_adj(n, edges)
    flow = 0
    scans = 0
    augs = 0
    while True:
        parent = [None] * n
        parent[s] = (-1, -1)
        q = collections.deque([s])
        while q and parent[t] is None:
            u = q.popleft()
            for idx, (v, cap, _) in enumerate(adj[u]):
                scans += 1
                if cap > 0 and parent[v] is None:
                    parent[v] = (u, idx)
                    if v == t:
                        break
                    q.append(v)
        if parent[t] is None:
            break
        augs += 1
        pushed = 10**18
        v = t
        while v != s:
            u, idx = parent[v]
            pushed = min(pushed, adj[u][idx][1])
            v = u
        v = t
        while v != s:
            u, idx = parent[v]
            adj[u][idx][1] -= pushed
            rev = adj[u][idx][2]
            adj[v][rev][1] += pushed
            v = u
        flow += pushed
    return flow, scans, augs

def capacity_scaling_ff(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> tuple[int, int, int]:
    adj = _build_adj(n, edges)
    max_c = max((c for _, _, c in edges), default=0)
    delta = 1
    while delta <= max_c:
        delta <<= 1
    delta >>= 1
    flow = 0
    scans = 0
    augs = 0
    while delta >= 1:
        while True:
            vis = [False] * n
            parent = [None] * n
            st = [s]; vis[s] = True
            while st and not vis[t]:
                u = st.pop()
                for idx, (v, cap, _) in enumerate(adj[u]):
                    scans += 1
                    if cap >= delta and not vis[v]:
                        vis[v] = True
                        parent[v] = (u, idx)
                        st.append(v)
            if not vis[t]:
                break
            augs += 1
            pushed = 10**18
            v = t
            while v != s:
                u, idx = parent[v]
                pushed = min(pushed, adj[u][idx][1])
                v = u
            v = t
            while v != s:
                u, idx = parent[v]
                adj[u][idx][1] -= pushed
                rev = adj[u][idx][2]
                adj[v][rev][1] += pushed
                v = u
            flow += pushed
        delta >>= 1
    return flow, scans, augs

def dfs_ford_fulkerson(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> tuple[int, int, int]:
    adj = _build_adj(n, edges)
    flow = 0
    scans = 0
    augs = 0
    while True:
        vis = [False] * n
        parent = [None] * n
        st = [s]; vis[s] = True
        while st and not vis[t]:
            u = st.pop()
            for idx, (v, cap, _) in enumerate(adj[u]):
                scans += 1
                if cap > 0 and not vis[v]:
                    vis[v] = True
                    parent[v] = (u, idx)
                    st.append(v)
        if not vis[t]:
            break
        augs += 1
        pushed = 10**18
        v = t
        while v != s:
            u, idx = parent[v]
            pushed = min(pushed, adj[u][idx][1])
            v = u
        v = t
        while v != s:
            u, idx = parent[v]
            adj[u][idx][1] -= pushed
            rev = adj[u][idx][2]
            adj[v][rev][1] += pushed
            v = u
        flow += pushed
    return flow, scans, augs

def gen_layered(rng: random.Random) -> tuple[int, list[tuple[int, int, int]], int, int]:
    # 6 layers x 30 nodes = 180 nodes (0=source, 179=sink)
    layers = 6; per = 30; n = layers * per
    edges = []
    for l in range(layers - 1):
        for i in range(per):
            u = l * per + i
            for v in rng.sample(range((l + 1) * per, (l + 2) * per), 4):
                edges.append((u, v, rng.randint(1, 1000)))
    # Connect source 0 to layer 0, layer 5 to sink n-1
    for i in range(1, per):
        edges.append((0, i, rng.randint(500, 1500)))
    for i in range((layers - 1) * per, n - 1):
        edges.append((i, n - 1, rng.randint(500, 1500)))
    return n, edges, 0, n - 1

def gen_bipartite(rng: random.Random) -> tuple[int, list[tuple[int, int, int]], int, int]:
    # 100 left + 100 right + source + sink = 202
    L = R = 100; s = 0; t = L + R + 1
    edges = []
    for u in range(1, L + 1):
        edges.append((s, u, 1))
        for v in rng.sample(range(L + 1, L + R + 1), 6):
            edges.append((u, v, 1))
    for v in range(L + 1, L + R + 1):
        edges.append((v, t, 1))
    return L + R + 2, edges, s, t

def run_experiment(seeds: int = 12) -> dict:
    methods = [
        ("Dinic", dinic_maxflow),
        ("Edmonds_Karp", edmonds_karp),
        ("Cap_Scaling_FF", capacity_scaling_ff),
        ("DFS_FF", dfs_ford_fulkerson),
    ]
    summary = {}
    for sc, gen in [("layered_sparse", gen_layered), ("bipartite_unit", gen_bipartite)]:
        agg = {m: {"ms": [], "scans": [], "phases": []} for m, _ in methods}
        for sd in range(seeds):
            n, edges, s, t = gen(random.Random(5000 + sd))
            ref_flow = None
            for mname, fn in methods:
                t0 = time.perf_counter()
                fl, scans, ph = fn(n, edges, s, t)
                dt = (time.perf_counter() - t0) * 1000.0
                if ref_flow is None:
                    ref_flow = fl
                else:
                    assert fl == ref_flow, f"Flow mismatch on {sc} seed {sd}: {mname}={fl} vs {ref_flow}"
                agg[mname]["ms"].append(dt)
                agg[mname]["scans"].append(scans)
                agg[mname]["phases"].append(ph)
        summary[sc] = {
            m: {
                "mean_ms": round(float(np.mean(v["ms"])), 3),
                "mean_scans": round(float(np.mean(v["scans"])), 1),
                "mean_phases_or_augs": round(float(np.mean(v["phases"])), 1),
            }
            for m, v in agg.items()
        }
    ls = summary["layered_sparse"]; bp = summary["bipartite_unit"]
    derived = {
        "h1_layered_dinic_vs_ek_scans_pct": round(100.0 * ls["Dinic"]["mean_scans"] / ls["Edmonds_Karp"]["mean_scans"], 2),
        "h1_layered_dinic_vs_ek_speedup_x": round(ls["Edmonds_Karp"]["mean_ms"] / max(1e-6, ls["Dinic"]["mean_ms"]), 2),
        "h2_bipartite_dinic_mean_phases": bp["Dinic"]["mean_phases_or_augs"],
        "h2_bipartite_dinic_vs_ek_speedup_x": round(bp["Edmonds_Karp"]["mean_ms"] / max(1e-6, bp["Dinic"]["mean_ms"]), 2),
    }
    return {"seeds": seeds, "summary": summary, "derived": derived}

def save_plot(res: dict, out_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    keys = ["Dinic", "Edmonds_Karp", "Cap_Scaling_FF", "DFS_FF"]
    labels = ["Dinic\n(Level+DFS)", "Edmonds-Karp\n(BFS)", "Capacity\nScaling FF", "DFS\nFord-Fulkerson"]
    colors = ["#16a34a", "#2563eb", "#f59e0b", "#dc2626"]
    for ax, sc, title in [
        (axes[0], "layered_sparse", "Layered Sparse Network (V=180, cap ∈ [1,1000])"),
        (axes[1], "bipartite_unit", "Unit Bipartite Matching (100+100 Nodes)"),
    ]:
        vals = [res["summary"][sc][k]["mean_ms"] for k in keys]
        bars = ax.bar(labels, vals, color=colors, width=0.55)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Runtime (ms)")
        ax.set_ylim(0, max(vals) * 1.24)
        ax.grid(axis="y", alpha=0.25)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.suptitle("Maximum Flow Benchmark: Dinic vs Edmonds-Karp vs Capacity-Scaling vs DFS FF (12 Seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_path)
    plt.close(fig)

def self_test() -> int:
    n, edges, s, t = gen_layered(random.Random(1))
    f1, _, _ = dinic_maxflow(n, edges, s, t)
    f2, _, _ = edmonds_karp(n, edges, s, t)
    f3, _, _ = capacity_scaling_ff(n, edges, s, t)
    f4, _, _ = dfs_ford_fulkerson(n, edges, s, t)
    assert f1 == f2 == f3 == f4 and f1 > 0
    print(f"maxflow_lab self-test: PASS (all 4 max-flow algorithms agree on flow={f1})")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
