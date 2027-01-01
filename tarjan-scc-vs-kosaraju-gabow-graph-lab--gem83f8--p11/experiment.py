#!/usr/bin/env python3
"""Exploratory R&D (P11): Iterative Tarjan SCC vs Kosaraju Two-Pass vs Gabow Path-Based SCC (V3)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(100, 112))  # 12 seeds
T_CRIT = 2.201  # df = 11, alpha = 0.05 two-sided


def gen_graph(n, avg_deg, rng):
    adj = [[] for _ in range(n)]
    m = n * avg_deg
    for _ in range(m):
        u = rng.randrange(n)
        v = rng.randrange(n)
        adj[u].append(v)
    return adj


def tarjan_scc(adj):
    n = len(adj)
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    st = []
    idx = 0
    sccs = []
    for root in range(n):
        if index[root] != -1:
            continue
        call = [(root, 0)]
        index[root] = low[root] = idx
        idx += 1
        st.append(root)
        on_stack[root] = True
        while call:
            u, it = call[-1]
            if it < len(adj[u]):
                call[-1] = (u, it + 1)
                v = adj[u][it]
                if index[v] == -1:
                    index[v] = low[v] = idx
                    idx += 1
                    st.append(v)
                    on_stack[v] = True
                    call.append((v, 0))
                elif on_stack[v]:
                    if index[v] < low[u]:
                        low[u] = index[v]
            else:
                call.pop()
                if call:
                    p = call[-1][0]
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
    return sccs


def kosaraju_scc(adj):
    n = len(adj)
    visited = [False] * n
    order = []
    for root in range(n):
        if visited[root]:
            continue
        visited[root] = True
        st = [(root, 0)]
        while st:
            u, it = st[-1]
            if it < len(adj[u]):
                st[-1] = (u, it + 1)
                v = adj[u][it]
                if not visited[v]:
                    visited[v] = True
                    st.append((v, 0))
            else:
                st.pop()
                order.append(u)
    radj = [[] for _ in range(n)]
    for u in range(n):
        for v in adj[u]:
            radj[v].append(u)
    visited = [False] * n
    sccs = []
    for root in reversed(order):
        if visited[root]:
            continue
        visited[root] = True
        comp = []
        st = [root]
        while st:
            u = st.pop()
            comp.append(u)
            for v in radj[u]:
                if not visited[v]:
                    visited[v] = True
                    st.append(v)
        sccs.append(comp)
    return sccs


def gabow_scc(adj):
    n = len(adj)
    preorder = [-1] * n
    comp_id = [-1] * n
    S, P = [], []
    counter = 0
    sccs = []
    for root in range(n):
        if preorder[root] != -1:
            continue
        preorder[root] = counter
        counter += 1
        S.append(root)
        P.append(root)
        call = [(root, 0)]
        while call:
            u, it = call[-1]
            if it < len(adj[u]):
                call[-1] = (u, it + 1)
                v = adj[u][it]
                if preorder[v] == -1:
                    preorder[v] = counter
                    counter += 1
                    S.append(v)
                    P.append(v)
                    call.append((v, 0))
                elif comp_id[v] == -1:
                    while preorder[P[-1]] > preorder[v]:
                        P.pop()
            else:
                call.pop()
                if P and P[-1] == u:
                    P.pop()
                    cid = len(sccs)
                    comp = []
                    while True:
                        w = S.pop()
                        comp_id[w] = cid
                        comp.append(w)
                        if w == u:
                            break
                    sccs.append(comp)
    return sccs


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        return m, 0.0, 0.0, False
    se = math.sqrt(var / len(d))
    t = m / se
    return m, math.sqrt(var), t, abs(t) > T_CRIT


def main():
    configs = [
        ("sparse_d2", 4000, 2),
        ("medium_d5", 4000, 5),
        ("dense_d12", 4000, 12),
    ]
    # Warmup
    w_adj = gen_graph(500, 3, random.Random(0))
    tarjan_scc(w_adj); kosaraju_scc(w_adj); gabow_scc(w_adj)

    algos = [("tarjan", tarjan_scc), ("kosaraju", kosaraju_scc), ("gabow", gabow_scc)]
    results = {"seeds": SEEDS, "t_crit": T_CRIT, "repeats_median": 3, "configs": {}}
    for label, n, deg in configs:
        t_tarjan, t_kosa, t_gabow = [], [], []
        for s in SEEDS:
            adj = gen_graph(n, deg, random.Random(s))
            order_rng = random.Random(s * 31 + deg)
            runs = {"tarjan": [], "kosaraju": [], "gabow": []}
            outs = {}
            for _ in range(3):
                perm = list(algos)
                order_rng.shuffle(perm)
                for name, fn in perm:
                    t0 = time.perf_counter()
                    res = fn(adj)
                    t1 = time.perf_counter()
                    runs[name].append((t1 - t0) * 1000.0)
                    outs[name] = res
            canon = lambda cs: sorted(sorted(c) for c in cs)
            assert canon(outs["tarjan"]) == canon(outs["kosaraju"]) == canon(outs["gabow"]), "SCC mismatch!"
            t_tarjan.append(statistics.median(runs["tarjan"]))
            t_kosa.append(statistics.median(runs["kosaraju"]))
            t_gabow.append(statistics.median(runs["gabow"]))

        _, _, tval_tk, sig_tk = paired_t(t_kosa, t_tarjan)
        _, _, tval_tg, sig_tg = paired_t(t_gabow, t_tarjan)
        results["configs"][label] = {
            "n": n, "avg_deg": deg,
            "tarjan_ms": round(statistics.mean(t_tarjan), 3),
            "tarjan_std": round(statistics.stdev(t_tarjan), 3),
            "kosaraju_ms": round(statistics.mean(t_kosa), 3),
            "kosaraju_std": round(statistics.stdev(t_kosa), 3),
            "gabow_ms": round(statistics.mean(t_gabow), 3),
            "gabow_std": round(statistics.stdev(t_gabow), 3),
            "speedup_tarjan_vs_kosaraju": round(sum(t_kosa) / sum(t_tarjan), 3),
            "paired_t_kosa_minus_tarjan": round(tval_tk, 3),
            "sig_tarjan_vs_kosa": sig_tk,
            "paired_t_gabow_minus_tarjan": round(tval_tg, 3),
            "sig_tarjan_vs_gabow": sig_tg,
        }
    all_faster_kosa = all(c["speedup_tarjan_vs_kosaraju"] >= 1.15 and c["sig_tarjan_vs_kosa"] for c in results["configs"].values())
    any_faster_kosa = any(c["speedup_tarjan_vs_kosaraju"] >= 1.15 and c["sig_tarjan_vs_kosa"] for c in results["configs"].values())
    results["verdict"] = "成立" if all_faster_kosa else ("有条件成立" if any_faster_kosa else "已否证")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    labels = list(results["configs"].keys())
    x = range(len(labels))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.2, 4.7), dpi=130)
    ax.bar([i - w for i in x], [results["configs"][k]["tarjan_ms"] for k in labels], w,
           yerr=[results["configs"][k]["tarjan_std"] for k in labels], capsize=3,
           label="Tarjan (1-pass)", color="#2563eb")
    ax.bar(x, [results["configs"][k]["gabow_ms"] for k in labels], w,
           yerr=[results["configs"][k]["gabow_std"] for k in labels], capsize=3,
           label="Gabow (1-pass)", color="#10b981")
    ax.bar([i + w for i in x], [results["configs"][k]["kosaraju_ms"] for k in labels], w,
           yerr=[results["configs"][k]["kosaraju_std"] for k in labels], capsize=3,
           label="Kosaraju (2-pass + transpose)", color="#f59e0b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["Sparse (deg=2)", "Medium (deg=5)", "Dense (deg=12)"])
    ax.set_ylabel("Mean Runtime (ms ± std, N=4000, 12 seeds)")
    ax.set_title("SCC Algorithms: Tarjan vs Gabow vs Kosaraju (Median-of-3, Randomized Order)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close()
    print("P11 DONE:", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
