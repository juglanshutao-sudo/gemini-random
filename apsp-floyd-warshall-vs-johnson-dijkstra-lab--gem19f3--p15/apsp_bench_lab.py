#!/usr/bin/env python3
"""Exploratory Lab P15: All-Pairs Shortest Paths (APSP) — Floyd-Warshall vs Johnson vs Repeated Dijkstra."""
import argparse, heapq, json, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INF = 10**12

def apsp_floyd_warshall(n, edges):
    dist = [[INF] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0
    for u, v, w in edges:
        if w < dist[u][v]:
            dist[u][v] = w
    ops = n * n * n
    for k in range(n):
        dk = dist[k]
        for i in range(n):
            dik = dist[i][k]
            if dik == INF:
                continue
            di = dist[i]
            for j in range(n):
                dkj = dk[j]
                if dkj == INF:
                    continue
                nd = dik + dkj
                if nd < di[j]:
                    di[j] = nd
    return dist, ops

def _dijkstra(n, adj, src):
    dist = [INF] * n
    dist[src] = 0
    pq = [(0, src)]
    ops = 0
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            ops += 1
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist, ops

def apsp_repeated_dijkstra(n, edges):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    total_ops = 0
    mat = []
    for s in range(n):
        d, ops = _dijkstra(n, adj, s)
        mat.append(d)
        total_ops += ops
    return mat, total_ops

def apsp_johnson(n, edges):
    # Bellman-Ford from virtual super-source with potential h[v] = 0 initially
    h = [0] * n
    ops = 0
    for _ in range(n - 1):
        updated = False
        for u, v, w in edges:
            ops += 1
            if h[u] + w < h[v]:
                h[v] = h[u] + w
                updated = True
        if not updated:
            break
    else:
        for u, v, w in edges:
            ops += 1
            if h[u] + w < h[v]:
                raise ValueError("Negative-weight cycle detected")
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w + h[u] - h[v]))
    mat = []
    for s in range(n):
        d, d_ops = _dijkstra(n, adj, s)
        ops += d_ops
        hs = h[s]
        mat.append([INF if d[t] == INF else d[t] - hs + h[t] for t in range(n)])
    return mat, ops

def gen_graph(rng, n, edge_count):
    edges = []
    # Guarantee connectivity backbone
    for i in range(n):
        edges.append((i, (i + 1) % n, rng.randint(1, 20)))
    seen = {(u, v) for u, v, _ in edges}
    while len(edges) < edge_count:
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u != v and (u, v) not in seen:
            seen.add((u, v))
            edges.append((u, v, rng.randint(1, 50)))
    return edges

ALGOS = {
    "Floyd_Warshall": apsp_floyd_warshall,
    "Johnson_APSP": apsp_johnson,
    "Repeated_Dijkstra": apsp_repeated_dijkstra,
}

def run_self_test():
    rng = random.Random(1915)
    edges = gen_graph(rng, 25, 100)
    fw, _ = apsp_floyd_warshall(25, edges)
    jo, _ = apsp_johnson(25, edges)
    rd, _ = apsp_repeated_dijkstra(25, edges)
    assert fw == jo == rd, "APSP distance matrix mismatch!"
    # Negative edge (connected + disconnected INF preservation) & negative-cycle detection
    neg_edges = [(0, 1, 4), (1, 2, -2), (0, 2, 5), (2, 3, 1), (3, 0, 3)]
    assert apsp_floyd_warshall(4, neg_edges)[0] == apsp_johnson(4, neg_edges)[0]
    neg_disc = [(0, 1, -2), (1, 2, 1), (3, 4, -5)]
    fw_d, _ = apsp_floyd_warshall(5, neg_disc)
    jo_d, _ = apsp_johnson(5, neg_disc)
    assert fw_d == jo_d and fw_d[0][3] == INF and fw_d[3][0] == INF
    neg_cyc = [(0, 1, 1), (1, 2, -3), (2, 0, 1)]
    try:
        apsp_johnson(3, neg_cyc)
        raise AssertionError("Failed to detect negative cycle")
    except ValueError:
        pass
    print(json.dumps({"self_test": "PASS", "neg_edge_verified": True, "neg_cycle_guarded": True}))

def run_benchmark(seeds=12):
    out = {"seeds": seeds, "summary": {}, "derived": {}}
    scenarios = {
        "sparse_v120_e360": (120, 360),
        "dense_v120_e8500": (120, 8500),
    }
    for sname, (n, m) in scenarios.items():
        acc = {k: {"ms": [], "ops": []} for k in ALGOS}
        for s in range(seeds):
            edges = gen_graph(random.Random(20261915 + s * 37 + m), n, m)
            ref = None
            for name, fn in ALGOS.items():
                t0 = time.perf_counter()
                mat, ops = fn(n, edges)
                dt = (time.perf_counter() - t0) * 1000.0
                if ref is None: ref = mat
                else: assert mat == ref
                acc[name]["ms"].append(dt)
                acc[name]["ops"].append(ops)
        out["summary"][sname] = {
            k: {"mean_ms": round(sum(v["ms"]) / seeds, 3), "mean_ops": round(sum(v["ops"]) / seeds, 1)}
            for k, v in acc.items()
        }
    sp = out["summary"]["sparse_v120_e360"]
    dn = out["summary"]["dense_v120_e8500"]
    out["derived"] = {
        "h1_sparse_johnson_vs_fw_ops_pct": round(100.0 * sp["Johnson_APSP"]["mean_ops"] / sp["Floyd_Warshall"]["mean_ops"], 2),
        "h1_sparse_johnson_vs_fw_speedup_x": round(sp["Floyd_Warshall"]["mean_ms"] / sp["Johnson_APSP"]["mean_ms"], 2),
        "h1_sparse_dijkstra_vs_fw_speedup_x": round(sp["Floyd_Warshall"]["mean_ms"] / sp["Repeated_Dijkstra"]["mean_ms"], 2),
        "h2_dense_johnson_vs_fw_speedup_x": round(dn["Floyd_Warshall"]["mean_ms"] / dn["Johnson_APSP"]["mean_ms"], 2),
        "h2_dense_fw_faster_than_johnson": dn["Floyd_Warshall"]["mean_ms"] < dn["Johnson_APSP"]["mean_ms"],
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=140)
    names = list(ALGOS.keys())
    colors = ["#ef4444", "#0284c7", "#10b981"]
    for ax, (sname, title) in zip(axes, [("sparse_v120_e360", "Sparse Graph (V=120, E=360)"), ("dense_v120_e8500", "Dense Graph (V=120, E=8500)")]):
        vals = [out["summary"][sname][n]["mean_ms"] for n in names]
        bars = ax.bar(names, vals, color=colors, width=0.52)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Wall-Clock Time (ms)")
        ax.set_ylim(0, max(vals) * 1.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=9)
    fig.suptitle("All-Pairs Shortest Paths (12 Seeds): Floyd-Warshall vs Johnson vs Repeated Dijkstra", fontsize=12, fontweight="bold")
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
