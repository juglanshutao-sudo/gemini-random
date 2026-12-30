#!/usr/bin/env python3
"""Exploratory R&D Lab P15 (Batch 27, V3): Graph Community Detection on Stochastic Block Models (12 Seeds).

Compares 4 algorithms on 4-community SBM graphs (N=48 nodes, 12 per community):
  - Louvain (full two-phase Blondel et al. 2008: Phase 1 local modularity moves + Phase 2 super-node coarsening)
  - Label Propagation (LPA asynchronous random order)
  - Girvan-Newman (iterative highest edge-betweenness removal to 4 components)
  - Spectral Bisection (recursive Fiedler vector sign split to 4 communities)

Preregistered Hypotheses:
  H1 (Clear SBM: p_in=0.55, p_out=0.04): Louvain achieves NMI >= 0.85 and beats LPA in mean NMI.
  H2 (Runtime Efficiency): Louvain is >= 5x faster than Girvan-Newman on N=48 SBM graphs.
  H3 (Fuzzy SBM: p_in=0.35, p_out=0.14): Louvain still achieves NMI >= 0.70 under high inter-community mixing.
"""
import argparse, collections, json, math, random, statistics, sys, time
from pathlib import Path

SEEDS = list(range(2701, 2713))
N_NODES = 48
N_COMMS = 4


def gen_sbm(p_in: float, p_out: float, seed: int):
    rng = random.Random(seed)
    truth = [i // (N_NODES // N_COMMS) for i in range(N_NODES)]
    adj = [set() for _ in range(N_NODES)]
    for i in range(N_NODES):
        for j in range(i + 1, N_NODES):
            p = p_in if truth[i] == truth[j] else p_out
            if rng.random() < p:
                adj[i].add(j)
                adj[j].add(i)
    return adj, truth


def modularity(adj, labels):
    m = sum(len(nb) for nb in adj) / 2.0
    if m == 0:
        return 0.0
    deg = [len(nb) for nb in adj]
    q = 0.0
    for i in range(len(adj)):
        for j in range(len(adj)):
            if labels[i] == labels[j]:
                aij = 1.0 if j in adj[i] else 0.0
                q += aij - (deg[i] * deg[j]) / (2.0 * m)
    return q / (2.0 * m)


def nmi(truth, pred):
    n = len(truth)
    ct = collections.Counter(truth)
    cp = collections.Counter(pred)
    joint = collections.Counter(zip(truth, pred))
    ht = -sum((v / n) * math.log(v / n) for v in ct.values())
    hp = -sum((v / n) * math.log(v / n) for v in cp.values())
    if ht + hp == 0:
        return 1.0
    mi = 0.0
    for (a, b), v in joint.items():
        mi += (v / n) * math.log((v * n) / (ct[a] * cp[b]))
    return 2.0 * mi / (ht + hp)


def detect_louvain(adj, seed: int):
    """Full two-phase Louvain (Blondel et al. 2008): Phase 1 local moves + Phase 2 super-node aggregation."""
    rng = random.Random(seed + 101)
    n0 = len(adj)
    # Build directed-weight adjacency dict: undirected edge (u, v) has w[u][v] = w[v][u] = 1.0
    # Self-loop weight w[u][u] stores sum of internal directed edge weights, so sum_v w[u][v] == deg(u)
    w_adj = [{v: 1.0 for v in adj[u]} for u in range(n0)]
    m2 = sum(sum(nb.values()) for nb in w_adj)
    if m2 == 0.0:
        return list(range(n0))

    # Map original nodes -> current super-node id
    node_to_super = list(range(n0))

    for _level in range(15):
        n = len(w_adj)
        deg = [sum(nb.values()) for nb in w_adj]
        comm = list(range(n))
        tot = list(deg)
        nodes = list(range(n))
        any_move_level = False

        # Phase 1: Local modularity optimization
        for _pass in range(30):
            moved = False
            rng.shuffle(nodes)
            for u in nodes:
                cu = comm[u]
                ku = deg[u]
                tot[cu] -= ku
                nbr_w = collections.defaultdict(float)
                for v, w in w_adj[u].items():
                    if v != u:
                        nbr_w[comm[v]] += w
                # Also allow staying in cu (even if no other node in cu)
                best_c = cu
                best_gain = nbr_w.get(cu, 0.0) - (tot[cu] * ku) / m2
                for c, ki_in in nbr_w.items():
                    gain = ki_in - (tot[c] * ku) / m2
                    if gain > best_gain + 1e-12:
                        best_gain = gain
                        best_c = c
                comm[u] = best_c
                tot[best_c] += ku
                if best_c != cu:
                    moved = True
                    any_move_level = True
            if not moved:
                break

        if not any_move_level:
            break

        # Renumber active communities 0..K-1
        unique_comms = sorted(set(comm))
        if len(unique_comms) == n:
            break
        remap = {c: idx for idx, c in enumerate(unique_comms)}
        comm = [remap[c] for c in comm]

        # Update original node -> super-node mapping
        node_to_super = [comm[s] for s in node_to_super]

        # Phase 2: Coarsen graph into super-nodes
        k_new = len(unique_comms)
        new_adj = [collections.defaultdict(float) for _ in range(k_new)]
        for u in range(n):
            cu = comm[u]
            for v, w in w_adj[u].items():
                cv = comm[v]
                new_adj[cu][cv] += w
        w_adj = [dict(d) for d in new_adj]

    return node_to_super


def detect_lpa(adj, seed: int):
    rng = random.Random(seed + 202)
    n = len(adj)
    labels = list(range(n))
    nodes = list(range(n))
    for _ in range(30):
        changed = False
        rng.shuffle(nodes)
        for u in nodes:
            if not adj[u]:
                continue
            cnt = collections.Counter(labels[v] for v in adj[u])
            mx = max(cnt.values())
            best = [k for k, v in cnt.items() if v == mx]
            new_l = rng.choice(best)
            if new_l != labels[u]:
                labels[u] = new_l
                changed = True
        if not changed:
            break
    return labels


def components(adj):
    n = len(adj)
    vis = [-1] * n
    cid = 0
    for s in range(n):
        if vis[s] != -1:
            continue
        q = collections.deque([s])
        vis[s] = cid
        while q:
            u = q.popleft()
            for v in adj[u]:
                if vis[v] == -1:
                    vis[v] = cid
                    q.append(v)
        cid += 1
    return vis, cid


def edge_betweenness(adj):
    n = len(adj)
    eb = collections.defaultdict(float)
    for s in range(n):
        stack = []
        pred = [[] for _ in range(n)]
        sigma = [0.0] * n
        sigma[s] = 1.0
        dist = [-1] * n
        dist[s] = 0
        q = collections.deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = [0.0] * n
        while stack:
            w = stack.pop()
            for v in pred[w]:
                c = (sigma[v] / sigma[w]) * (1.0 + delta[w])
                e = (v, w) if v < w else (w, v)
                eb[e] += c
                delta[v] += c
    return eb


def detect_girvan_newman(adj, target_k=4):
    g = [set(nb) for nb in adj]
    labels, k = components(g)
    while k < target_k:
        eb = edge_betweenness(g)
        if not eb:
            break
        u, v = max(eb.items(), key=lambda kv: kv[1])[0]
        g[u].remove(v)
        g[v].remove(u)
        labels, k = components(g)
    return labels


def fiedler_split(adj, subset, seed: int):
    m = len(subset)
    if m <= 2:
        return subset[:1], subset[1:]
    idx = {u: i for i, u in enumerate(subset)}
    sub_adj = [[idx[v] for v in adj[u] if v in idx] for u in subset]
    max_d = max((len(nb) for nb in sub_adj), default=1) + 1.0
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(m)]
    for _ in range(60):
        mean_v = sum(vec) / m
        vec = [v - mean_v for v in vec]
        norm = math.sqrt(sum(v * v for v in vec)) + 1e-12
        vec = [v / norm for v in vec]
        nxt = [0.0] * m
        for i in range(m):
            lv = len(sub_adj[i]) * vec[i] - sum(vec[j] for j in sub_adj[i])
            nxt[i] = (2.0 * max_d) * vec[i] - lv
        vec = nxt
    med = statistics.median(vec)
    left = [subset[i] for i in range(m) if vec[i] <= med]
    right = [subset[i] for i in range(m) if vec[i] > med]
    if not left or not right:
        return subset[:m // 2], subset[m // 2:]
    return left, right


def detect_spectral(adj, seed: int):
    a, b = fiedler_split(adj, list(range(len(adj))), seed + 301)
    a1, a2 = fiedler_split(adj, a, seed + 302)
    b1, b2 = fiedler_split(adj, b, seed + 303)
    labels = [0] * len(adj)
    for cid, grp in enumerate((a1, a2, b1, b2)):
        for u in grp:
            labels[u] = cid
    return labels


def run_self_test() -> int:
    adj, truth = gen_sbm(0.75, 0.01, 2701)
    lv = detect_louvain(adj, 2701)
    assert nmi(truth, lv) > 0.95 and len(set(lv)) == 4, f"Louvain failed clean 4-block SBM: k={len(set(lv))}, nmi={nmi(truth, lv)}"
    assert nmi(truth, detect_girvan_newman(adj, 4)) > 0.90
    assert nmi(truth, detect_spectral(adj, 2701)) > 0.80
    print("[PASS] P15 community detection self-test passed (2-phase Louvain/GN/Spectral recover clean 4-block SBM).")
    return 0


def run_benchmark():
    regimes = [("clear_sbm", 0.55, 0.04), ("fuzzy_sbm", 0.35, 0.14)]
    algos = ["Louvain", "LPA", "GirvanNewman", "Spectral"]
    summary = {r[0]: {} for r in regimes}
    for rname, pin, pout in regimes:
        for aname in algos:
            nmis, qs, ms = [], [], []
            for sd in SEEDS:
                adj, truth = gen_sbm(pin, pout, sd)
                t0 = time.perf_counter()
                if aname == "Louvain":
                    pred = detect_louvain(adj, sd)
                elif aname == "LPA":
                    pred = detect_lpa(adj, sd)
                elif aname == "GirvanNewman":
                    pred = detect_girvan_newman(adj, 4)
                else:
                    pred = detect_spectral(adj, sd)
                ms.append((time.perf_counter() - t0) * 1000.0)
                nmis.append(nmi(truth, pred))
                qs.append(modularity(adj, pred))
            summary[rname][aname] = {
                "nmi_mean": round(statistics.mean(nmis), 4),
                "nmi_std": round(statistics.stdev(nmis), 4),
                "q_mean": round(statistics.mean(qs), 4),
                "time_ms_mean": round(statistics.mean(ms), 3),
            }

    lv_c = summary["clear_sbm"]["Louvain"]["nmi_mean"]
    lpa_c = summary["clear_sbm"]["LPA"]["nmi_mean"]
    h1 = (lv_c >= 0.85) and (lv_c > lpa_c)

    gn_t = summary["clear_sbm"]["GirvanNewman"]["time_ms_mean"]
    lv_t = summary["clear_sbm"]["Louvain"]["time_ms_mean"]
    speedup = gn_t / max(lv_t, 1e-6)
    h2 = speedup >= 5.0

    lv_f = summary["fuzzy_sbm"]["Louvain"]["nmi_mean"]
    h3 = lv_f >= 0.70

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-27b4",
        "project_id": "community-louvain-lpa-girvan-newman-lab--gem27b4--p15",
        "seeds": SEEDS,
        "n_nodes": N_NODES,
        "summary": summary,
        "hypothesis_checks": {
            "H1_louvain_clear_nmi": lv_c,
            "H1_lpa_clear_nmi": lpa_c,
            "H1_pass": h1,
            "H2_gn_to_louvain_speedup": round(speedup, 2),
            "H2_pass": h2,
            "H3_louvain_fuzzy_nmi": lv_f,
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#10b981", "#f59e0b", "#ef4444", "#38bdf8"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, rname, title in zip(axes, ["clear_sbm", "fuzzy_sbm"], ["Clear SBM (p_in=0.55, p_out=0.04)", "Fuzzy SBM (p_in=0.35, p_out=0.14)"]):
        vals = [summary[rname][a]["nmi_mean"] for a in algos]
        stds = [summary[rname][a]["nmi_std"] for a in algos]
        bars = ax.bar(algos, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Normalized Mutual Information (NMI)")
        ax.set_ylim(0, 1.15)
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=15)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Graph Community Detection Benchmark (12 Seeds, N=48, 2-Phase Louvain)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P15] Verdict={verdict} | H1={h1} (Louvain={lv_c:.3f} vs LPA={lpa_c:.3f}) H2={h2} (speedup={speedup:.1f}x) H3={h3} (fuzzy={lv_f:.3f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
