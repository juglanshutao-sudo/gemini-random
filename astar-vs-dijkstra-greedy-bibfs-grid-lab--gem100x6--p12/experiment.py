#!/usr/bin/env python3
"""Exploratory R&D P12: A* (Manhattan) vs Dijkstra, Greedy Best-First & Bidirectional BFS on 2D Grids (gem100x6-p12).

Falsifiable Hypothesis:
  On 4-connected 40x40 grids, A* (Manhattan) guarantees optimal shortest-path length while expanding >=40%
  fewer nodes than Dijkstra on open/random-obstacle grids, whereas Greedy Best-First expands fewer nodes on
  open grids but loses optimality (path length > optimal) on concave U-trap obstacles and Bidirectional BFS
  matches optimality while beating A* on deep concave traps.
"""

from __future__ import annotations

import heapq
import json
import math
import random
from collections import deque
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [2003 + i * 41 for i in range(12)]
SIZE = 40
T_CRIT_DF11 = 2.201


def gen_grid(kind: str, seed: int) -> tuple[list[list[int]], tuple[int, int], tuple[int, int]]:
    rng = random.Random(seed)
    g = [[0] * SIZE for _ in range(SIZE)]
    start = (2, 2)
    goal = (SIZE - 3, SIZE - 3)
    if kind == "open_sparse":
        for _ in range(int(SIZE * SIZE * 0.12)):
            r, c = rng.randrange(SIZE), rng.randrange(SIZE)
            if (r, c) not in (start, goal):
                g[r][c] = 1
    elif kind == "random_maze":
        for _ in range(int(SIZE * SIZE * 0.26)):
            r, c = rng.randrange(SIZE), rng.randrange(SIZE)
            if (r, c) not in (start, goal):
                g[r][c] = 1
    elif kind == "concave_utrap":
        # Deep U-shaped wall blocking direct diagonal near the center + light jitter
        wall_c = 24 + (seed % 5) - 2
        for r in range(8, 33):
            g[r][wall_c] = 1
        for c in range(10, wall_c + 1):
            g[8][c] = 1
            g[32][c] = 1
        for _ in range(45):
            r, c = rng.randrange(SIZE), rng.randrange(SIZE)
            if (r, c) not in (start, goal) and not (7 <= r <= 33 and 9 <= c <= wall_c + 1):
                g[r][c] = 1
    else:
        raise ValueError(kind)
    return g, start, goal


def neighbors(g: list[list[int]], r: int, c: int):
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < SIZE and 0 <= nc < SIZE and g[nr][nc] == 0:
            yield nr, nc


def run_astar(g, start, goal, weight: float = 1.0) -> tuple[int, int]:
    """weight=0 -> Dijkstra, weight=1 -> A*, weight=inf -> Greedy (handled separately)."""
    pq = [(0, 0, start)]
    dist = {start: 0}
    expanded = 0
    while pq:
        _, d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        expanded += 1
        if u == goal:
            return d, expanded
        for v in neighbors(g, u[0], u[1]):
            nd = d + 1
            if nd < dist.get(v, 10**9):
                dist[v] = nd
                h = abs(v[0] - goal[0]) + abs(v[1] - goal[1])
                heapq.heappush(pq, (nd + weight * h, nd, v))
    return -1, expanded


def run_greedy(g, start, goal) -> tuple[int, int]:
    h0 = abs(start[0] - goal[0]) + abs(start[1] - goal[1])
    pq = [(h0, 0, start)]
    seen = {start}
    expanded = 0
    while pq:
        _, d, u = heapq.heappop(pq)
        expanded += 1
        if u == goal:
            return d, expanded
        for v in neighbors(g, u[0], u[1]):
            if v not in seen:
                seen.add(v)
                h = abs(v[0] - goal[0]) + abs(v[1] - goal[1])
                heapq.heappush(pq, (h, d + 1, v))
    return -1, expanded


def run_bibfs(g, start, goal) -> tuple[int, int]:
    if start == goal:
        return 0, 1
    df = {start: 0}
    db = {goal: 0}
    qf = deque([start])
    qb = deque([goal])
    expanded = 0
    best = 10**9
    while qf and qb:
        # Expand smaller frontier level
        if len(qf) <= len(qb):
            for _ in range(len(qf)):
                u = qf.popleft()
                du = df[u]
                if du >= best:
                    continue
                expanded += 1
                for v in neighbors(g, u[0], u[1]):
                    if v not in df:
                        df[v] = du + 1
                        if v in db and df[v] + db[v] < best:
                            best = df[v] + db[v]
                        qf.append(v)
        else:
            for _ in range(len(qb)):
                u = qb.popleft()
                du = db[u]
                if du >= best:
                    continue
                expanded += 1
                for v in neighbors(g, u[0], u[1]):
                    if v not in db:
                        db[v] = du + 1
                        if v in df and df[v] + db[v] < best:
                            best = df[v] + db[v]
                        qb.append(v)
        if best < 10**9:
            return best, expanded
    return (-1 if best == 10**9 else best), expanded


def paired_t(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    var = sum((d - mean_d) ** 2 for d in diffs) / (len(diffs) - 1)
    if var == 0.0:
        return {"mean_diff": mean_d, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    t = mean_d / math.sqrt(var / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t, "deterministic": False, "significant": abs(t) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["open_sparse", "random_maze", "concave_utrap"]
    algos = ["AStar", "Dijkstra", "GreedyBFS", "BiBFS"]
    exp_raw = {r: {a: [] for a in algos} for r in regimes}
    subopt_raw = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            # Ensure solvable grid
            attempt = 0
            while True:
                g, st, gl = gen_grid(r, s + attempt * 10000)
                d_dij, e_dij = run_astar(g, st, gl, weight=0.0)
                if d_dij > 0:
                    break
                attempt += 1
            d_as, e_as = run_astar(g, st, gl, weight=1.0)
            d_gr, e_gr = run_greedy(g, st, gl)
            d_bi, e_bi = run_bibfs(g, st, gl)
            assert d_as == d_dij and d_bi == d_dij, f"Optimality broken in {r} seed {s}: dij={d_dij} as={d_as} bi={d_bi}"
            assert d_gr >= d_dij, f"Greedy shorter than optimal?! {d_gr} < {d_dij}"
            for a, e, d in (("AStar", e_as, d_as), ("Dijkstra", e_dij, d_dij), ("GreedyBFS", e_gr, d_gr), ("BiBFS", e_bi, d_bi)):
                exp_raw[r][a].append(e)
                subopt_raw[r][a].append((d - d_dij) / d_dij * 100.0)

    summary = {}
    stats = {}
    for r in regimes:
        summary[r] = {
            a: {
                "expanded_mean": float(np.mean(exp_raw[r][a])),
                "expanded_std": float(np.std(exp_raw[r][a], ddof=1)),
                "subopt_pct_mean": float(np.mean(subopt_raw[r][a])),
            } for a in algos
        }
        stats[r] = {
            "AStar_vs_Dijkstra": paired_t(exp_raw[r]["AStar"], exp_raw[r]["Dijkstra"]),
            "AStar_vs_BiBFS": paired_t(exp_raw[r]["AStar"], exp_raw[r]["BiBFS"]),
            "AStar_vs_GreedyBFS": paired_t(exp_raw[r]["AStar"], exp_raw[r]["GreedyBFS"]),
        }

    open_red = (summary["open_sparse"]["Dijkstra"]["expanded_mean"] - summary["open_sparse"]["AStar"]["expanded_mean"]) / summary["open_sparse"]["Dijkstra"]["expanded_mean"] * 100.0
    maze_red = (summary["random_maze"]["Dijkstra"]["expanded_mean"] - summary["random_maze"]["AStar"]["expanded_mean"]) / summary["random_maze"]["Dijkstra"]["expanded_mean"] * 100.0
    greedy_subopt_u = summary["concave_utrap"]["GreedyBFS"]["subopt_pct_mean"]
    bibfs_beats_as_u = summary["concave_utrap"]["BiBFS"]["expanded_mean"] < summary["concave_utrap"]["AStar"]["expanded_mean"]

    if open_red >= 40.0 and maze_red >= 40.0 and greedy_subopt_u > 0.0 and bibfs_beats_as_u:
        verdict = "成立"
    elif open_red >= 40.0 and greedy_subopt_u > 0.0:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "astar-vs-dijkstra-greedy-bibfs-grid-lab--gem100x6--p12",
        "grid_size": SIZE,
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_DF11,
        "summary": summary,
        "paired_t": stats,
        "open_sparse_astar_vs_dijkstra_reduction_pct": round(open_red, 2),
        "random_maze_astar_vs_dijkstra_reduction_pct": round(maze_red, 2),
        "concave_utrap_greedy_subopt_pct": round(greedy_subopt_u, 2),
        "bibfs_beats_astar_on_utrap": bibfs_beats_as_u,
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=130)
    x = np.arange(len(regimes))
    width = 0.19
    colors = ["#2563eb", "#64748b", "#ef4444", "#10b981"]
    labels = ["Open Sparse (12%)", "Random Maze (26%)", "Concave U-Trap"]
    for i, a in enumerate(algos):
        means = [summary[r][a]["expanded_mean"] for r in regimes]
        stds = [summary[r][a]["expanded_std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=a, color=colors[i], alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + max(stds) + 25, f"{m:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Expanded Nodes (mean ± SD, 12 seeds)")
    ax.set_title(f"A* vs Dijkstra / Greedy / BiBFS on {SIZE}x{SIZE} Grids — Verdict: {verdict_en}", pad=12)
    ax.set_ylim(0, max(summary[r][a]["expanded_mean"] for r in regimes for a in algos) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", ncol=2, frameon=True)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P12 PASS | verdict={verdict} | open_red={open_red:.1f}% maze_red={maze_red:.1f}% greedy_utrap_subopt={greedy_subopt_u:.2f}% bibfs_beats_as_u={bibfs_beats_as_u}")


if __name__ == "__main__":
    main()
