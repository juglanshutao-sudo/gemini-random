import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from centrality import pagerank, katz_centrality, brandes_betweenness, harmonic_closeness

def make_ba(n, m, rng):
    adj = [set() for _ in range(n)]
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            adj[i].add(j); adj[j].add(i)
    targets = []
    for i in range(m + 1):
        targets.extend([i] * len(adj[i]))
    for u in range(m + 1, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(int(targets[rng.integers(0, len(targets))]))
        for v in chosen:
            adj[u].add(v); adj[v].add(u)
            targets.append(u); targets.append(v)
    return [sorted(a) for a in adj]

def make_barbell(k=18, bridge=6):
    # Two k-cliques joined by a path of length bridge
    n = 2 * k + bridge
    adj = [set() for _ in range(n)]
    for i in range(k):
        for j in range(i + 1, k):
            adj[i].add(j); adj[j].add(i)
    off = k + bridge
    for i in range(off, off + k):
        for j in range(i + 1, off + k):
            adj[i].add(j); adj[j].add(i)
    prev = k - 1
    for b in range(k, k + bridge):
        adj[prev].add(b); adj[b].add(prev)
        prev = b
    adj[prev].add(off); adj[off].add(prev)
    return [sorted(a) for a in adj]

def make_sbm_bridge(n_per_comm=30, p_in=0.22, rng=None):
    n = 2 * n_per_comm + 1
    adj = [set() for _ in range(n)]
    for base in (0, n_per_comm):
        for i in range(base, base + n_per_comm):
            for j in range(i + 1, base + n_per_comm):
                if rng.random() < p_in:
                    adj[i].add(j); adj[j].add(i)
    # Single bridge broker node at index n-1
    broker = n - 1
    for u in (0, 1, n_per_comm, n_per_comm + 1):
        adj[broker].add(u); adj[u].add(broker)
    return [sorted(a) for a in adj]

def run_benchmark():
    rng = np.random.default_rng(42)
    graphs = {
        "BA_ScaleFree(n=120)": make_ba(120, 3, rng),
        "Barbell(k=18,b=6)": make_barbell(18, 6),
        "SBM_Broker(n=61)": make_sbm_bridge(30, 0.22, rng),
    }
    methods = {
        "PageRank": pagerank,
        "Katz": katz_centrality,
        "Betweenness": brandes_betweenness,
        "Closeness": harmonic_closeness,
    }
    results = {"graphs": {}, "scaling": []}
    for gname, adj in graphs.items():
        gres = {}
        scores = {}
        for mname, mfn in methods.items():
            _ = mfn(adj)
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                sc = mfn(adj)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scores[mname] = sc
            top5 = [int(i) for i in np.argsort(-sc)[:5]]
            gres[mname] = {"time_ms": float(np.median(ts)), "top5": top5, "max_val": float(np.max(sc))}
        # Compute Jaccard overlap of top-5 vs Betweenness
        bt5 = set(gres["Betweenness"]["top5"])
        for mname in methods:
            s5 = set(gres[mname]["top5"])
            gres[mname]["top5_jaccard_vs_betweenness"] = float(len(s5 & bt5) / len(s5 | bt5))
        results["graphs"][gname] = gres

    for n in [40, 80, 140, 220]:
        adj = make_ba(n, 3, np.random.default_rng(n))
        row = {"n": n}
        for mname, mfn in methods.items():
            t0 = time.perf_counter()
            _ = mfn(adj)
            row[mname] = float((time.perf_counter() - t0) * 1000.0)
        results["scaling"].append(row)

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=140)
    colors = {"PageRank": "#1f77b4", "Katz": "#ff7f0e", "Betweenness": "#d62728", "Closeness": "#2ca02c"}
    markers = {"PageRank": "o", "Katz": "s", "Betweenness": "^", "Closeness": "D"}

    ax = axes[0]
    ns = [r["n"] for r in results["scaling"]]
    for mname in methods:
        ax.loglog(ns, [r[mname] for r in results["scaling"]], marker=markers[mname], color=colors[mname], linewidth=2, label=mname)
    ax.set_title("A. Runtime Scaling on BA(m=3) Graphs")
    ax.set_xlabel("Vertices n (log)")
    ax.set_ylabel("Runtime ms (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    gnames = list(graphs.keys())
    x = np.arange(len(gnames))
    w = 0.25
    for idx, mname in enumerate(["PageRank", "Katz", "Closeness"]):
        vals = [results["graphs"][g][mname]["top5_jaccard_vs_betweenness"] for g in gnames]
        ax.bar(x + (idx - 1) * w, vals, w, label=mname, color=colors[mname])
    ax.set_xticks(x)
    ax.set_xticklabels(["BA(120)", "Barbell", "SBM Broker"], fontsize=9.5)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("Top-5 Jaccard vs Betweenness")
    ax.set_title("B. Top-5 Hub Agreement vs Bridge Betweenness")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9)

    fig.suptitle("Network Centrality Benchmark: PageRank vs Katz vs Brandes Betweenness vs Closeness (V1)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P03 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
