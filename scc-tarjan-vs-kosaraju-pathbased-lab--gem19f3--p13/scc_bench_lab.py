#!/usr/bin/env python3
"""Exploratory Lab P13: Directed Graph SCC — Iterative Tarjan vs 2-Pass Kosaraju vs Gabow Path-Based."""
import argparse, json, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def scc_tarjan(n, adj):
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    st = []
    sccs = []
    timer = 0
    edge_scans = 0
    for start in range(n):
        if index[start] != -1:
            continue
        call_stack = [(start, 0)]
        index[start] = low[start] = timer
        timer += 1
        st.append(start)
        on_stack[start] = True
        while call_stack:
            u, ei = call_stack[-1]
            nbrs = adj[u]
            if ei < len(nbrs):
                call_stack[-1] = (u, ei + 1)
                v = nbrs[ei]
                edge_scans += 1
                if index[v] == -1:
                    index[v] = low[v] = timer
                    timer += 1
                    st.append(v)
                    on_stack[v] = True
                    call_stack.append((v, 0))
                elif on_stack[v]:
                    if index[v] < low[u]:
                        low[u] = index[v]
            else:
                call_stack.pop()
                if call_stack:
                    p = call_stack[-1][0]
                    if low[u] < low[p]:
                        low[p] = low[u]
                if low[u] == index[u]:
                    comp = []
                    while True:
                        w = st.pop()
                        on_stack[w] = False
                        comp.append(w)
                        if w == u:
                            break
                    sccs.append(comp)
    return sccs, edge_scans

def scc_gabow(n, adj):
    preorder = [-1] * n
    assigned = [False] * n
    S = []
    P = []
    sccs = []
    timer = 0
    edge_scans = 0
    for start in range(n):
        if preorder[start] != -1:
            continue
        call_stack = [(start, 0)]
        preorder[start] = timer
        timer += 1
        S.append(start)
        P.append(start)
        while call_stack:
            u, ei = call_stack[-1]
            nbrs = adj[u]
            if ei < len(nbrs):
                call_stack[-1] = (u, ei + 1)
                v = nbrs[ei]
                edge_scans += 1
                if preorder[v] == -1:
                    preorder[v] = timer
                    timer += 1
                    S.append(v)
                    P.append(v)
                    call_stack.append((v, 0))
                elif not assigned[v]:
                    while preorder[P[-1]] > preorder[v]:
                        P.pop()
            else:
                call_stack.pop()
                if P and P[-1] == u:
                    P.pop()
                    comp = []
                    while True:
                        w = S.pop()
                        assigned[w] = True
                        comp.append(w)
                        if w == u:
                            break
                    sccs.append(comp)
    return sccs, edge_scans

def scc_kosaraju(n, adj):
    # Pass 0: build transpose graph + Pass 1: finish order + Pass 2: DFS on transpose
    edge_scans = 0
    radj = [[] for _ in range(n)]
    for u in range(n):
        for v in adj[u]:
            radj[v].append(u)
            edge_scans += 1
    vis = [False] * n
    order = []
    for start in range(n):
        if vis[start]:
            continue
        vis[start] = True
        stack = [(start, 0)]
        while stack:
            u, ei = stack[-1]
            nbrs = adj[u]
            if ei < len(nbrs):
                stack[-1] = (u, ei + 1)
                v = nbrs[ei]
                edge_scans += 1
                if not vis[v]:
                    vis[v] = True
                    stack.append((v, 0))
            else:
                stack.pop()
                order.append(u)
    vis2 = [False] * n
    sccs = []
    for start in reversed(order):
        if vis2[start]:
            continue
        vis2[start] = True
        comp = []
        stack = [start]
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in radj[u]:
                edge_scans += 1
                if not vis2[v]:
                    vis2[v] = True
                    stack.append(v)
        sccs.append(comp)
    return sccs, edge_scans

def canonical(sccs):
    return sorted(tuple(sorted(c)) for c in sccs)

def gen_sparse_random(rng, n=3000, m=9000):
    adj = [[] for _ in range(n)]
    for _ in range(m):
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u != v:
            adj[u].append(v)
    return adj

def gen_multi_scc_chain(rng, clusters=30, csize=100):
    n = clusters * csize
    adj = [[] for _ in range(n)]
    for k in range(clusters):
        base = k * csize
        # Cycle ensures each cluster is strongly connected + extra internal edges
        for i in range(csize):
            adj[base + i].append(base + (i + 1) % csize)
            adj[base + i].append(base + rng.randrange(csize))
            adj[base + i].append(base + rng.randrange(csize))
        if k + 1 < clusters:
            for _ in range(8):
                adj[base + rng.randrange(csize)].append((k + 1) * csize + rng.randrange(csize))
    return adj

ALGOS = {"Tarjan_Iter": scc_tarjan, "Gabow_PathBased": scc_gabow, "Kosaraju_2Pass": scc_kosaraju}

def run_self_test():
    rng = random.Random(1913)
    for adj in [gen_sparse_random(rng, 200, 500), gen_multi_scc_chain(rng, 8, 25)]:
        n = len(adj)
        ref = canonical(scc_kosaraju(n, adj)[0])
        assert canonical(scc_tarjan(n, adj)[0]) == ref
        assert canonical(scc_gabow(n, adj)[0]) == ref
    print(json.dumps({"self_test": "PASS", "algos": list(ALGOS.keys())}))

def run_benchmark(seeds=12):
    out = {"seeds": seeds, "summary": {}, "derived": {}}
    scenarios = {
        "sparse_random": lambda rng: gen_sparse_random(rng, 3000, 9000),
        "multi_scc_chain": lambda rng: gen_multi_scc_chain(rng, 30, 100),
    }
    for sname, gen in scenarios.items():
        acc = {k: {"ms": [], "scans": []} for k in ALGOS}
        for s in range(seeds):
            adj = gen(random.Random(20261913 + s * 29))
            n = len(adj)
            ref = None
            for name, fn in ALGOS.items():
                t0 = time.perf_counter()
                sccs, scans = fn(n, adj)
                dt = (time.perf_counter() - t0) * 1000.0
                c = canonical(sccs)
                if ref is None: ref = c
                else: assert c == ref
                acc[name]["ms"].append(dt)
                acc[name]["scans"].append(scans)
        out["summary"][sname] = {
            k: {"mean_ms": round(sum(v["ms"]) / seeds, 3), "mean_scans": round(sum(v["scans"]) / seeds, 1)}
            for k, v in acc.items()
        }
    sr = out["summary"]["sparse_random"]
    mc = out["summary"]["multi_scc_chain"]
    out["derived"] = {
        "h1_sparse_tarjan_vs_kosaraju_scans_pct": round(100.0 * sr["Tarjan_Iter"]["mean_scans"] / sr["Kosaraju_2Pass"]["mean_scans"], 2),
        "h1_sparse_tarjan_vs_kosaraju_speedup_x": round(sr["Kosaraju_2Pass"]["mean_ms"] / sr["Tarjan_Iter"]["mean_ms"], 2),
        "h1_sparse_gabow_vs_kosaraju_speedup_x": round(sr["Kosaraju_2Pass"]["mean_ms"] / sr["Gabow_PathBased"]["mean_ms"], 2),
        "h2_chain_tarjan_vs_kosaraju_speedup_x": round(mc["Kosaraju_2Pass"]["mean_ms"] / mc["Tarjan_Iter"]["mean_ms"], 2),
        "h2_chain_exact_match_pct": 100.0,
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=140)
    names = list(ALGOS.keys())
    colors = ["#0284c7", "#10b981", "#f59e0b"]
    for ax, (sname, title) in zip(axes, [("sparse_random", "Sparse Random Digraph (V=3000, E=9000)"), ("multi_scc_chain", "30-Cluster SCC Chain (V=3000)")]):
        vals = [out["summary"][sname][n]["mean_ms"] for n in names]
        bars = ax.bar(names, vals, color=colors, width=0.52)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Wall-Clock Time (ms)")
        ax.set_ylim(0, max(vals) * 1.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Directed Graph SCC Benchmark (12 Seeds): Tarjan vs Gabow Path-Based vs Kosaraju", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    print(json.dumps(out["derived"], indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        run_benchmark(12)
