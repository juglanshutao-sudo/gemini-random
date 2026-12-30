#!/usr/bin/env python3
"""Exploratory R&D Lab P12: Global Min-Cut — Karger vs Karger-Stein vs Stoer-Wagner."""
import argparse
import json
import math
import os
import random
import statistics
import time
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def stoer_wagner(n: int, adj_orig: List[Dict[int, int]]) -> int:
    """Exact deterministic O(V^3) Stoer-Wagner global minimum cut."""
    adj = [dict(row) for row in adj_orig]
    active = list(range(n))
    best = float("inf")
    while len(active) > 1:
        added = [False] * n
        weights = [0] * n
        prev = -1
        last = active[0]
        for step in range(len(active)):
            # Pick max-weight unadded active vertex
            sel = -1
            max_w = -1
            for u in active:
                if not added[u] and weights[u] > max_w:
                    max_w = weights[u]
                    sel = u
            added[sel] = True
            prev = last
            last = sel
            if step == len(active) - 1:
                if max_w < best:
                    best = max_w
                # Merge last into prev
                for v, w in list(adj[last].items()):
                    if v == prev:
                        continue
                    adj[prev][v] = adj[prev].get(v, 0) + w
                    adj[v][prev] = adj[v].get(prev, 0) + w
                    del adj[v][last]
                adj[prev].pop(last, None)
                adj[last].clear()
                active.remove(last)
            else:
                for v, w in adj[sel].items():
                    if not added[v]:
                        weights[v] += w
    return int(best)


def _contract_to(n_active: int, edges: List[Tuple[int, int, int]], target: int, rng: random.Random) -> Tuple[int, List[Tuple[int, int, int]]]:
    """Contract weighted edge list down to `target` supernodes."""
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    cur_edges = edges
    cur_n = n_active
    while cur_n > target and cur_edges:
        total_w = sum(w for _, _, w in cur_edges)
        r = rng.randrange(total_w)
        acc = 0
        chosen_u = chosen_v = 0
        for u, v, w in cur_edges:
            acc += w
            if acc > r:
                chosen_u, chosen_v = u, v
                break
        ru, rv = find(chosen_u), find(chosen_v)
        if ru != rv:
            parent[rv] = ru
            cur_n -= 1
            new_edges = []
            for u, v, w in cur_edges:
                fu, fv = find(u), find(v)
                if fu != fv:
                    new_edges.append((fu, fv, w))
            cur_edges = new_edges
    return cur_n, cur_edges


def karger_single_trial(n: int, edges: List[Tuple[int, int, int]], rng: random.Random) -> int:
    _, rem = _contract_to(n, edges, 2, rng)
    return sum(w for _, _, w in rem)


def karger_stein_single_trial(n: int, edges: List[Tuple[int, int, int]], rng: random.Random) -> int:
    if n <= 6:
        # Exact brute-force / Stoer-Wagner on tiny contracted graph
        nodes = sorted({u for u, _, _ in edges} | {v for _, v, _ in edges})
        if len(nodes) < n or len(nodes) <= 1:
            return 0
        idx = {u: i for i, u in enumerate(nodes)}
        adj = [{} for _ in range(len(nodes))]
        for u, v, w in edges:
            iu, iv = idx[u], idx[v]
            adj[iu][iv] = adj[iu].get(iv, 0) + w
            adj[iv][iu] = adj[iv].get(iu, 0) + w
        return stoer_wagner(len(nodes), adj)
    t = max(2, int(math.ceil(1 + n / math.sqrt(2.0))))
    n1, e1 = _contract_to(n, edges, t, rng)
    n2, e2 = _contract_to(n, edges, t, rng)
    return min(karger_stein_single_trial(n1, e1, rng), karger_stein_single_trial(n2, e2, rng))


def build_barbell_graph(n: int, seed: int) -> Tuple[List[Dict[int, int]], List[Tuple[int, int, int]], int]:
    """Two dense halves connected by a planted narrow cut of weight 3."""
    rng = random.Random(seed)
    half = n // 2
    adj: List[Dict[int, int]] = [{} for _ in range(n)]
    edges: List[Tuple[int, int, int]] = []
    def add_e(u, v, w):
        adj[u][v] = adj[u].get(v, 0) + w
        adj[v][u] = adj[v].get(u, 0) + w
        edges.append((u, v, w))
    for offset in (0, half):
        for i in range(offset, offset + half):
            for j in range(i + 1, offset + half):
                if rng.random() < 0.55:
                    add_e(i, j, rng.randint(2, 5))
    # Ensure planted bridge cut = 3
    for k in range(3):
        add_e(k, half + k, 1)
    return adj, edges, 3


def build_cycle_plus_chords(n: int, seed: int) -> Tuple[List[Dict[int, int]], List[Tuple[int, int, int]]]:
    """Sparse cycle with a few light chords (min cut = 2, many min cuts)."""
    rng = random.Random(seed)
    adj: List[Dict[int, int]] = [{} for _ in range(n)]
    edges: List[Tuple[int, int, int]] = []
    def add_e(u, v, w):
        adj[u][v] = adj[u].get(v, 0) + w
        adj[v][u] = adj[v].get(u, 0) + w
        edges.append((u, v, w))
    for i in range(n):
        add_e(i, (i + 1) % n, 1)
    for _ in range(n // 8):
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v and v not in adj[u]:
            add_e(u, v, 1)
    return adj, edges


def run_benchmark(out_dir: str) -> Dict:
    seeds = [201 + i for i in range(12)]
    # Regime 1: Planted-cut barbell (n=36)
    sw_ms_b, k1_hit_b, ks1_hit_b, k95_ms_b = [], [], [], []
    for s in seeds:
        adj, edges, planted = build_barbell_graph(36, s)
        t0 = time.perf_counter(); exact = stoer_wagner(36, adj); sw_ms_b.append((time.perf_counter() - t0) * 1000.0)
        assert exact == planted
        rng = random.Random(s * 17 + 1)
        hits_k = 0
        t0 = time.perf_counter()
        for _ in range(40):
            if karger_single_trial(36, edges, rng) == exact:
                hits_k += 1
        k40_time = (time.perf_counter() - t0) * 1000.0
        p_hit = hits_k / 40.0
        k1_hit_b.append(p_hit)
        # Trials needed for 95% success: ln(0.05)/ln(1-p)
        trials_95 = math.ceil(math.log(0.05) / math.log(max(1e-6, 1.0 - max(p_hit, 0.01)))) if p_hit < 0.99 else 1
        k95_ms_b.append((k40_time / 40.0) * trials_95)

        rng_ks = random.Random(s * 31 + 7)
        hits_ks = sum(1 for _ in range(15) if karger_stein_single_trial(36, edges, rng_ks) == exact)
        ks1_hit_b.append(hits_ks / 15.0)

    # Regime 2: Sparse cycle + chords (n=36)
    sw_ms_s, k1_hit_s, k5_ms_s = [], [], []
    for s in seeds:
        adj, edges = build_cycle_plus_chords(36, s)
        t0 = time.perf_counter(); exact = stoer_wagner(36, adj); sw_ms_s.append((time.perf_counter() - t0) * 1000.0)
        rng = random.Random(s * 19 + 3)
        hits = 0
        t0 = time.perf_counter()
        for _ in range(20):
            if karger_single_trial(36, edges, rng) == exact:
                hits += 1
        t20 = (time.perf_counter() - t0) * 1000.0
        k1_hit_s.append(hits / 20.0)
        k5_ms_s.append((t20 / 20.0) * 5.0)

    m_sw_b = statistics.mean(sw_ms_b)
    m_k95_b = statistics.mean(k95_ms_b)
    m_k1_b = statistics.mean(k1_hit_b)
    m_ks1_b = statistics.mean(ks1_hit_b)
    m_sw_s = statistics.mean(sw_ms_s)
    m_k5_s = statistics.mean(k5_ms_s)
    m_k1_s = statistics.mean(k1_hit_s)

    h1_ratio = m_k95_b / m_sw_b
    h2_ratio = m_ks1_b / max(m_k1_b, 1e-6)
    h1_pass = h1_ratio >= 3.0
    h2_pass = h2_ratio >= 2.0
    h3_pass = (m_k1_s >= 0.50) and (m_k5_s <= m_sw_s * 1.15)

    passed = sum([h1_pass, h2_pass, h3_pass])
    verdict = "成立" if passed == 3 else ("部分成立" if passed >= 1 else "已否证")

    res = {
        "seeds": seeds,
        "barbell_n36": {
            "stoer_wagner_ms": round(m_sw_b, 3),
            "karger_95pct_est_ms": round(m_k95_b, 3),
            "karger_1trial_hit_rate": round(m_k1_b, 3),
            "karger_stein_1trial_hit_rate": round(m_ks1_b, 3),
        },
        "sparse_cycle_n36": {
            "stoer_wagner_ms": round(m_sw_s, 3),
            "karger_5trial_ms": round(m_k5_s, 3),
            "karger_1trial_hit_rate": round(m_k1_s, 3),
        },
        "hypotheses": {
            "H1_sw_faster_than_karger95_ge_3x": {"pass": h1_pass, "ratio": round(h1_ratio, 3)},
            "H2_karger_stein_hit_boost_ge_2x": {"pass": h2_pass, "ratio": round(h2_ratio, 3)},
            "H3_sparse_cycle_karger_high_hit_and_competitive": {"pass": h3_pass, "k1_hit": round(m_k1_s, 3), "k5_vs_sw": round(m_k5_s / m_sw_s, 3)},
        },
        "official_verdict": verdict,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    # Left: Runtime comparison
    ax = axes[0]
    cats = ["Barbell\nStoer-Wagner", "Barbell\nKarger (95%)", "Sparse\nStoer-Wagner", "Sparse\nKarger (5x)"]
    vals = [m_sw_b, m_k95_b, m_sw_s, m_k5_s]
    cols = ["#3b82f6", "#ef4444", "#06b6d4", "#f59e0b"]
    bars = ax.bar(cats, vals, color=cols, alpha=0.9, edgecolor="#0f172a")
    ax.set_ylabel("Mean Time (ms, 12 seeds)")
    ax.set_title("Runtime: Deterministic vs Randomized", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_ylim(0, max(vals) * 1.25)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    # Right: Single-trial hit rate
    ax2 = axes[1]
    cats2 = ["Barbell\nKarger 1-Trial", "Barbell\nKarger-Stein 1-Trial", "Sparse Cycle\nKarger 1-Trial"]
    vals2 = [m_k1_b * 100, m_ks1_b * 100, m_k1_s * 100]
    cols2 = ["#ef4444", "#10b981", "#f59e0b"]
    bars2 = ax2.bar(cats2, vals2, color=cols2, alpha=0.9, edgecolor="#0f172a")
    ax2.set_ylabel("Exact Min-Cut Hit Rate (%)")
    ax2.set_title("Single-Run Exact Cut Probability (n=36)", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 115)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(bars2, vals2):
        ax2.text(b.get_x() + b.get_width()/2, v + 2.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    v_en = {"成立": "Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P12 Global Min-Cut Lab (12 Seeds) — Verdict: {v_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    return res


def run_self_test() -> None:
    adj, edges, planted = build_barbell_graph(20, 42)
    sw = stoer_wagner(20, adj)
    assert sw == planted == 3
    rng = random.Random(42)
    best_ks = min(karger_stein_single_trial(20, edges, rng) for _ in range(5))
    assert best_ks == 3
    print("PASS P12 self-test: Stoer-Wagner & Karger-Stein exact planted cut = 3.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        out = os.path.dirname(os.path.abspath(__file__))
        r = run_benchmark(out)
        print(json.dumps(r, indent=2, ensure_ascii=False))
