#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 70 P13): Push-Relabel vs Dinic vs Edmonds-Karp Max-Flow."""
from __future__ import annotations
from collections import deque
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(7013, 7025))  # 12 seeds
T_CRIT_11 = 2.201


def edmonds_karp(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> int:
    adj: list[list[list[int]]] = [[] for _ in range(n)]
    for u, v, c in edges:
        adj[u].append([v, c, len(adj[v])])
        adj[v].append([u, 0, len(adj[u]) - 1])
    flow = 0
    while True:
        parent: list[tuple[int, int] | None] = [None] * n
        parent[s] = (-1, -1)
        q = deque([s])
        while q and parent[t] is None:
            u = q.popleft()
            for idx, (v, cap, _) in enumerate(adj[u]):
                if cap > 0 and parent[v] is None:
                    parent[v] = (u, idx)
                    if v == t:
                        break
                    q.append(v)
        if parent[t] is None:
            break
        aug = 10**18
        v = t
        while v != s:
            u, idx = parent[v]  # type: ignore
            aug = min(aug, adj[u][idx][1])
            v = u
        v = t
        while v != s:
            u, idx = parent[v]  # type: ignore
            adj[u][idx][1] -= aug
            rev = adj[u][idx][2]
            adj[v][rev][1] += aug
            v = u
        flow += aug
    return flow


def dinic(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> int:
    adj: list[list[list[int]]] = [[] for _ in range(n)]
    for u, v, c in edges:
        adj[u].append([v, c, len(adj[v])])
        adj[v].append([u, 0, len(adj[u]) - 1])
    flow = 0
    while True:
        level = [-1] * n
        level[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in adj[u]:
                if cap > 0 and level[v] == -1:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[t] == -1:
            break
        it = [0] * n
        def dfs(u: int, pushed: int) -> int:
            if u == t or pushed == 0:
                return pushed
            while it[u] < len(adj[u]):
                e = adj[u][it[u]]
                v, cap, rev = e
                if cap > 0 and level[v] == level[u] + 1:
                    tr = dfs(v, pushed if pushed < cap else cap)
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
    return flow


def push_relabel_fifo(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> int:
    adj: list[list[list[int]]] = [[] for _ in range(n)]
    for u, v, c in edges:
        adj[u].append([v, c, len(adj[v])])
        adj[v].append([u, 0, len(adj[u]) - 1])
    height = [0] * n
    height[s] = n
    excess = [0] * n
    in_q = [False] * n
    q: deque[int] = deque()
    for e in adj[s]:
        v, cap, rev = e
        if cap > 0:
            e[1] = 0
            adj[v][rev][1] += cap
            excess[v] += cap
            excess[s] -= cap
            if v != s and v != t and not in_q[v]:
                in_q[v] = True
                q.append(v)
    cur = [0] * n
    while q:
        u = q.popleft()
        in_q[u] = False
        while excess[u] > 0:
            if cur[u] < len(adj[u]):
                e = adj[u][cur[u]]
                v, cap, rev = e
                if cap > 0 and height[u] == height[v] + 1:
                    d = excess[u] if excess[u] < cap else cap
                    e[1] -= d
                    adj[v][rev][1] += d
                    excess[u] -= d
                    excess[v] += d
                    if v != s and v != t and not in_q[v] and excess[v] > 0:
                        in_q[v] = True
                        q.append(v)
                else:
                    cur[u] += 1
            else:
                min_h = 10**9
                for v, cap, _ in adj[u]:
                    if cap > 0 and height[v] < min_h:
                        min_h = height[v]
                if min_h == 10**9:
                    break
                height[u] = min_h + 1
                cur[u] = 0
    return excess[t]


def gen_sparse_grid(seed: int) -> tuple[int, list[tuple[int, int, int]], int, int]:
    rng = random.Random(seed)
    rows, cols = 10, 10
    n = rows * cols
    edges = []
    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            if c + 1 < cols:
                edges.append((u, u + 1, rng.randint(1, 30)))
            if r + 1 < rows:
                edges.append((u, u + cols, rng.randint(1, 30)))
            if r + 1 < rows and c + 1 < cols and rng.random() < 0.35:
                edges.append((u, u + cols + 1, rng.randint(1, 20)))
    return n, edges, 0, n - 1


def gen_dense_graph(seed: int) -> tuple[int, list[tuple[int, int, int]], int, int]:
    rng = random.Random(seed + 999)
    n = 65
    edges = []
    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < 0.38:
                edges.append((u, v, rng.randint(1, 50)))
                if rng.random() < 0.25:
                    edges.append((v, u, rng.randint(1, 25)))
    return n, edges, 0, n - 1


def paired_t(a: list[float], b: list[float]) -> dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    md = sum(diffs) / n
    var = sum((d - md) ** 2 for d in diffs) / (n - 1)
    sd = math.sqrt(var)
    t_val = 0.0 if (sd == 0.0 and md == 0.0) else ((1e9 if md > 0 else -1e9) if sd == 0.0 else md / (sd / math.sqrt(n)))
    return {"mean_diff": md, "sd_diff": sd, "t_stat": t_val, "df": n - 1, "significant": abs(t_val) > T_CRIT_11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = {"sparse_grid": gen_sparse_grid, "dense_er": gen_dense_graph}
    algos = {"dinic": dinic, "edmonds_karp": edmonds_karp, "push_relabel": push_relabel_fifo}
    times: dict[str, dict[str, list[float]]] = {r: {a: [] for a in algos} for r in regimes}

    for rname, gen in regimes.items():
        for seed in SEEDS:
            n, edges, s, t = gen(seed)
            flows = {}
            for aname, fn in algos.items():
                t0 = time.perf_counter()
                f = fn(n, edges, s, t)
                ms = (time.perf_counter() - t0) * 1000.0
                flows[aname] = f
                times[rname][aname].append(ms)
            assert len(set(flows.values())) == 1, f"Max-flow mismatch on {rname} seed {seed}: {flows}"

    summary = {
        r: {a: sum(times[r][a]) / len(times[r][a]) for a in algos}
        for r in regimes
    }
    t_sparse_ek_vs_dinic = paired_t(times["sparse_grid"]["edmonds_karp"], times["sparse_grid"]["dinic"])
    t_sparse_pr_vs_dinic = paired_t(times["sparse_grid"]["push_relabel"], times["sparse_grid"]["dinic"])
    t_dense_ek_vs_dinic = paired_t(times["dense_er"]["edmonds_karp"], times["dense_er"]["dinic"])
    t_dense_pr_vs_dinic = paired_t(times["dense_er"]["push_relabel"], times["dense_er"]["dinic"])

    dinic_beats_both_sparse = (summary["sparse_grid"]["dinic"] * 2.0 <= summary["sparse_grid"]["edmonds_karp"]) and (summary["sparse_grid"]["dinic"] * 2.0 <= summary["sparse_grid"]["push_relabel"])
    pr_beats_dinic_dense = summary["dense_er"]["push_relabel"] < summary["dense_er"]["dinic"]
    if dinic_beats_both_sparse and pr_beats_dinic_dense:
        verdict = "成立"
    elif summary["sparse_grid"]["dinic"] < summary["sparse_grid"]["edmonds_karp"] and summary["sparse_grid"]["dinic"] < summary["sparse_grid"]["push_relabel"]:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "seeds": SEEDS,
        "summary_ms": summary,
        "tests": {
            "sparse_ek_minus_dinic": t_sparse_ek_vs_dinic,
            "sparse_pr_minus_dinic": t_sparse_pr_vs_dinic,
            "dense_ek_minus_dinic": t_dense_ek_vs_dinic,
            "dense_pr_minus_dinic": t_dense_pr_vs_dinic,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=150)
    names_ord = ["dinic", "edmonds_karp", "push_relabel"]
    lbls = ["Dinic", "Edmonds-Karp", "Push-Relabel\n(FIFO)"]
    cols = ["#0284c7", "#e11d48", "#f59e0b"]
    for ax, rname, title in [
        (ax1, "sparse_grid", "Sparse 10x10 Grid (V=100, 12 seeds)"),
        (ax2, "dense_er", "Dense Random Graph (V=65, p=0.38, 12 seeds)"),
    ]:
        vals = [summary[rname][a] for a in names_ord]
        bars = ax.bar(lbls, vals, color=cols, width=0.52)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.03, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9)
        ax.set_title(title)
        ax.set_ylabel("Mean Runtime (ms)")
        ax.set_ylim(0, max(vals) * 1.25)
        ax.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_dir / "results_chart.png")
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict}, sparse(D/EK/PR)={summary['sparse_grid']['dinic']:.2f}/{summary['sparse_grid']['edmonds_karp']:.2f}/{summary['sparse_grid']['push_relabel']:.2f}ms, dense(D/EK/PR)={summary['dense_er']['dinic']:.2f}/{summary['dense_er']['edmonds_karp']:.2f}/{summary['dense_er']['push_relabel']:.2f}ms")


if __name__ == "__main__":
    main()
