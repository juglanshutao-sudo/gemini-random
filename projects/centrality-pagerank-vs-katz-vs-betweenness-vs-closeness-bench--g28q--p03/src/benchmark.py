import json, os, time
import numpy as np
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from centrality import pagerank, katz_centrality, brandes_betweenness, harmonic_closeness

def make_ba(n, m, rng):
    adj = [set() for _ in range(n)]
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            adj[i].add(j); adj[j].add(i)
    targets = [i for i in range(m + 1) for _ in range(len(adj[i]))]
    for u in range(m + 1, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(int(targets[rng.integers(0, len(targets))]))
        for v in chosen:
            adj[u].add(v); adj[v].add(u)
            targets.extend([u, v])
    return [sorted(a) for a in adj]

def make_barbell(k=18, bridge=6):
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
        adj[prev].add(b); adj[b].add(prev); prev = b
    adj[prev].add(off); adj[off].add(prev)
    return [sorted(a) for a in adj]

def make_sbm_bridge(n_per_comm=30, p_in=0.25, rng=None):
    n = 2 * n_per_comm + 1
    adj = [set() for _ in range(n)]
    for base in (0, n_per_comm):
        # Spanning ring guarantees connectedness inside each community
        for i in range(n_per_comm):
            u, v = base + i, base + ((i + 1) % n_per_comm)
            adj[u].add(v); adj[v].add(u)
        for i in range(base, base + n_per_comm):
            for j in range(i + 1, base + n_per_comm):
                if rng.random() < p_in:
                    adj[i].add(j); adj[j].add(i)
    broker = n - 1
    for u in (0, 1, n_per_comm, n_per_comm + 1):
        adj[broker].add(u); adj[u].add(broker)
    return [sorted(a) for a in adj]

def run_benchmark():
    rng = np.random.default_rng(42)
    graphs = {
        "BA(120)": make_ba(120, 3, rng),
        "Barbell": make_barbell(18, 6),
        "SBM_Broker": make_sbm_bridge(30, 0.25, rng),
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
            gres[mname] = {"time_ms_median": float(np.median(ts)), "max_val": float(np.max(sc))}
        bt = scores["Betweenness"]
        for mname in methods:
            rho = float(spearmanr(scores[mname], bt).statistic)
            gres[mname]["spearman_vs_betweenness"] = rho
        results["graphs"][gname] = gres

    ns = [40, 80, 160, 320]
    for n in ns:
        adj = make_ba(n, 3, np.random.default_rng(n))
        row = {"n": n}
        for mname, mfn in methods.items():
            _ = mfn(adj)
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                _ = mfn(adj)
                ts.append((time.perf_counter() - t0) * 1000.0)
            row[mname] = float(np.median(ts))
            row[f"{mname}_iqr"] = float(np.percentile(ts, 75) - np.percentile(ts, 25))
        results["scaling"].append(row)

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0), dpi=140)
    colors = {"PageRank": "#1f77b4", "Katz": "#ff7f0e", "Betweenness": "#d62728", "Closeness": "#2ca02c"}
    markers = {"PageRank": "o", "Katz": "s", "Betweenness": "^", "Closeness": "D"}

    ax = axes[0]
    for mname in methods:
        ys = [r[mname] for r in results["scaling"]]
        es = [r[f"{mname}_iqr"] / 2.0 for r in results["scaling"]]
        ax.errorbar(ns, ys, yerr=es, marker=markers[mname], color=colors[mname], linewidth=2, capsize=3, label=mname)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(ns); ax.set_xticklabels([str(n) for n in ns]); ax.minorticks_off()
    ax.set_title("A. Runtime Scaling on BA(m=3) (CSR Sparse vs BFS)")
    ax.set_xlabel("Vertices n (log)")
    ax.set_ylabel("Median Runtime ms ± IQR/2 (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    gnames = list(graphs.keys())
    x = np.arange(len(gnames))
    w = 0.25
    for idx, mname in enumerate(["PageRank", "Katz", "Closeness"]):
        vals = [results["graphs"][g][mname]["spearman_vs_betweenness"] for g in gnames]
        bars = ax.bar(x + (idx - 1) * w, vals, w, label=mname, color=colors[mname])
        for bar, v in zip(bars, vals):
            if v >= 0:
                ax.text(bar.get_x() + bar.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=7.8)
            else:
                ax.text(bar.get_x() + bar.get_width() / 2, v - 0.03, f"{v:.2f}", ha="center", va="top", fontsize=7.8)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(gnames, fontsize=9.5)
    ax.set_ylim(-0.78, 1.18)
    ax.set_ylabel("Spearman Rank Correlation vs Betweenness")
    ax.set_title("B. Full-Graph Rank Agreement Across Topologies")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="lower right", fontsize=8.5, framealpha=0.92)

    fig.suptitle("Network Centrality Benchmark (V2: Exact Katz Fixed-Point + CSR Vectorization)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P03 V2 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
