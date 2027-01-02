#!/usr/bin/env python3
"""Exploratory R&D (P13): Dial's Bucket-Queue Dijkstra vs Binary-Heap Dijkstra, SPFA & Bellman-Ford."""
import collections, heapq, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [11430 + i for i in range(12)]
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = sum(d) / n
    var_d = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_val, "df": n - 1, "t_crit": T_CRIT_11, "significant": abs(t_val) > T_CRIT_11}

def median_time_ms(fn, reps=3):
    vals = []
    res = None
    for _ in range(reps):
        t0 = time.perf_counter()
        res = fn()
        vals.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(vals), res

def gen_graph(n, avg_deg, max_w, seed):
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    for i in range(n - 1):
        w = rng.randint(1, max_w)
        adj[i].append((i + 1, w))
    extra = n * avg_deg - (n - 1)
    for _ in range(extra):
        u = rng.randrange(n); v = rng.randrange(n)
        if u != v:
            adj[u].append((v, rng.randint(1, max_w)))
    return adj

def dijkstra_heap(adj, src=0):
    n = len(adj); INF = 10**18
    dist = [INF] * n; dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d != dist[u]: continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist

def dijkstra_dial(adj, max_w, src=0):
    n = len(adj); INF = 10**18
    dist = [INF] * n; dist[src] = 0
    B = max_w + 1
    buckets = [[] for _ in range(B)]
    buckets[0].append(src)
    in_b = 1; cur_d = 0
    while in_b > 0:
        b = buckets[cur_d % B]
        while not b:
            cur_d += 1
            b = buckets[cur_d % B]
        while b:
            u = b.pop()
            in_b -= 1
            if dist[u] < cur_d:
                continue
            for v, w in adj[u]:
                nd = cur_d + w
                if nd < dist[v]:
                    dist[v] = nd
                    buckets[nd % B].append(v)
                    in_b += 1
        cur_d += 1
    return dist

def spfa(adj, src=0):
    n = len(adj); INF = 10**18
    dist = [INF] * n; dist[src] = 0
    inq = [False] * n; inq[src] = True
    q = collections.deque([src])
    while q:
        u = q.popleft(); inq[u] = False
        du = dist[u]
        for v, w in adj[u]:
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                if not inq[v]:
                    q.append(v); inq[v] = True
    return dist

def bellman_ford(adj, src=0):
    n = len(adj); INF = 10**18
    dist = [INF] * n; dist[src] = 0
    for _ in range(n - 1):
        changed = False
        for u in range(n):
            du = dist[u]
            if du == INF: continue
            for v, w in adj[u]:
                nd = du + w
                if nd < dist[v]:
                    dist[v] = nd; changed = True
        if not changed: break
    return dist

def safe_log_yerr(means, stds):
    lo = [min(s, m * 0.80) for m, s in zip(means, stds)]
    return [lo, stds]

def main():
    N = 2000; DEG = 8
    # Warmup
    adj_w = gen_graph(500, 6, 10, 11400)
    dijkstra_heap(adj_w); dijkstra_dial(adj_w, 10); spfa(adj_w); bellman_ford(adj_w)

    small_w = {"dial": [], "heap": [], "spfa": [], "bellman_ford": []}
    large_w = {"dial": [], "heap": [], "spfa": []}

    for seed in SEEDS:
        adj_s = gen_graph(N, DEG, max_w=10, seed=seed)
        th, d_h = median_time_ms(lambda a=adj_s: dijkstra_heap(a))
        td, d_d = median_time_ms(lambda a=adj_s: dijkstra_dial(a, 10))
        ts, d_s = median_time_ms(lambda a=adj_s: spfa(a))
        tb, d_b = median_time_ms(lambda a=adj_s: bellman_ford(a), reps=1)
        assert d_h == d_d == d_s == d_b, "Exact shortest-path mismatch!"
        small_w["heap"].append(th); small_w["dial"].append(td); small_w["spfa"].append(ts); small_w["bellman_ford"].append(tb)

        adj_l = gen_graph(N, DEG, max_w=5000, seed=seed + 100)
        th2, dh2 = median_time_ms(lambda a=adj_l: dijkstra_heap(a))
        td2, dd2 = median_time_ms(lambda a=adj_l: dijkstra_dial(a, 5000))
        ts2, ds2 = median_time_ms(lambda a=adj_l: spfa(a))
        assert dh2 == dd2 == ds2, "Large-W shortest-path mismatch!"
        large_w["heap"].append(th2); large_w["dial"].append(td2); large_w["spfa"].append(ts2)

    w_sweep = [5, 20, 100, 500, 2500]
    sweep = {"dial": [], "heap": [], "spfa": []}
    sweep_std = {"dial": [], "heap": [], "spfa": []}
    for mw in w_sweep:
        vd, vh, vs = [], [], []
        for seed in SEEDS:
            adj = gen_graph(N, DEG, max_w=mw, seed=seed + mw)
            vd.append(median_time_ms(lambda a=adj, w=mw: dijkstra_dial(a, w))[0])
            vh.append(median_time_ms(lambda a=adj: dijkstra_heap(a))[0])
            vs.append(median_time_ms(lambda a=adj: spfa(a))[0])
        sweep["dial"].append(sum(vd) / len(vd)); sweep_std["dial"].append(float(np.std(vd, ddof=1)))
        sweep["heap"].append(sum(vh) / len(vh)); sweep_std["heap"].append(float(np.std(vh, ddof=1)))
        sweep["spfa"].append(sum(vs) / len(vs)); sweep_std["spfa"].append(float(np.std(vs, ddof=1)))

    t_small_heap_minus_dial = paired_t(small_w["heap"], small_w["dial"])
    t_small_spfa_minus_dial = paired_t(small_w["spfa"], small_w["dial"])
    t_large_heap_minus_dial = paired_t(large_w["heap"], large_w["dial"])
    t_large_spfa_minus_dial = paired_t(large_w["spfa"], large_w["dial"])
    ms = {k: sum(v) / len(v) for k, v in small_w.items()}
    ml = {k: sum(v) / len(v) for k, v in large_w.items()}

    # Honest verdict:
    # NEVER return "成立" when Dial is slower than Binary Heap in large-W (ml["dial"] > ml["heap"]).
    dial_wins_small = ms["dial"] < ms["heap"] and t_small_heap_minus_dial["significant"]
    dial_slower_large = ml["dial"] > ml["heap"]
    dial_wins_large = ml["dial"] < ml["heap"] and t_large_heap_minus_dial["significant"]
    if dial_wins_small and dial_wins_large:
        verdict = "成立"
    elif dial_wins_small and dial_slower_large:
        verdict = "有条件成立"
    elif (ms["dial"] < ms["bellman_ford"]) and (dial_wins_small or dial_slower_large):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "seeds": SEEDS,
        "verdict": verdict,
        "small_W10_ms": {k: {"mean": ms[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in small_w.items()},
        "large_W5000_ms": {k: {"mean": ml[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in large_w.items()},
        "paired_t_small_heap_minus_dial": t_small_heap_minus_dial,
        "paired_t_small_spfa_minus_dial": t_small_spfa_minus_dial,
        "paired_t_large_heap_minus_dial": t_large_heap_minus_dial,
        "paired_t_large_spfa_minus_dial": t_large_spfa_minus_dial,
        "w_sweep": {"W": w_sweep, "means_ms": sweep, "stds_ms": sweep_std}
    }
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.5), dpi=140)
    sm_m = [ms["dial"], ms["heap"], ms["spfa"], ms["bellman_ford"]]
    sm_s = [float(np.std(small_w[k], ddof=1)) for k in ("dial", "heap", "spfa", "bellman_ford")]
    axes[0].bar(["Dial", "BinHeap", "SPFA", "Bellman-Ford"], sm_m, yerr=safe_log_yerr(sm_m, sm_s),
                capsize=4, color=["#2563eb", "#10b981", "#f59e0b", "#ef4444"], alpha=0.88)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Runtime (ms, log scale)")
    axes[0].set_title("A. Small Integer Weights (W=10, N=2000)")
    axes[0].grid(axis="y", alpha=0.3)

    lg_m = [ml["dial"], ml["heap"], ml["spfa"]]
    lg_s = [float(np.std(large_w[k], ddof=1)) for k in ("dial", "heap", "spfa")]
    axes[1].bar(["Dial", "BinHeap", "SPFA"], lg_m, yerr=safe_log_yerr(lg_m, lg_s),
                capsize=4, color=["#2563eb", "#10b981", "#f59e0b"], alpha=0.88)
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Runtime (ms, log scale)")
    axes[1].set_title("B. Large Integer Weights (W=5000, N=2000)")
    axes[1].grid(axis="y", alpha=0.3)

    for kname, lab, mk, col in (("dial", "Dial Bucket", "o", "#2563eb"), ("heap", "Binary Heap", "s", "#10b981"), ("spfa", "SPFA", "^", "#f59e0b")):
        axes[2].errorbar(w_sweep, sweep[kname], yerr=safe_log_yerr(sweep[kname], sweep_std[kname]),
                         marker=mk, capsize=3, label=lab, color=col, linewidth=2)
    axes[2].set_xscale("log"); axes[2].set_yscale("log")
    axes[2].set_xlabel("Max Edge Weight W (log)")
    axes[2].set_ylabel("Runtime (ms, log)")
    axes[2].set_title("C. Crossover vs Max Weight W (12 Seeds)")
    axes[2].legend(fontsize=8)
    axes[2].grid(True, alpha=0.3)

    fig.suptitle(f"P13: Dial Bucket-Queue vs Binary-Heap / SPFA / Bellman-Ford (12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"), dpi=140)
    plt.close()
    print(f"P13_DONE verdict={verdict} small_dial={ms['dial']:.2f}ms small_heap={ms['heap']:.2f}ms large_dial={ml['dial']:.2f}ms large_heap={ml['heap']:.2f}ms")

if __name__ == "__main__":
    main()
