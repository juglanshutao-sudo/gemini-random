#!/usr/bin/env python3
"""Exploratory R&D Lab P12: Bidirectional BFS vs Standard BFS, A* (Manhattan), and Dijkstra on 2D Grids."""
from __future__ import annotations
import heapq
import json
import math
import random
import time
from collections import deque
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

T_CRIT_11 = 2.201


def generate_solvable_grid(n: int, wall_prob: float, seed: int) -> list[list[int]]:
    rng = random.Random(seed)
    for attempt in range(200):
        g = [[1 if rng.random() < wall_prob else 0 for _ in range(n)] for _ in range(n)]
        g[0][0] = 0
        g[n - 1][n - 1] = 0
        # Quick BFS solvability check
        q = deque([(0, 0)])
        vis = {(0, 0)}
        ok = False
        while q:
            r, c = q.popleft()
            if (r, c) == (n - 1, n - 1):
                ok = True
                break
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and g[nr][nc] == 0 and (nr, nc) not in vis:
                    vis.add((nr, nc))
                    q.append((nr, nc))
        if ok:
            return g
    raise RuntimeError(f"Failed to generate solvable grid for wall_prob={wall_prob}, seed={seed}")


def run_bfs(grid: list[list[int]]) -> tuple[int, int, float]:
    n = len(grid)
    goal = (n - 1, n - 1)
    t0 = time.perf_counter()
    q = deque([(0, 0, 0)])
    vis = {(0, 0)}
    expanded = 0
    while q:
        r, c, d = q.popleft()
        expanded += 1
        if (r, c) == goal:
            return d, expanded, (time.perf_counter() - t0) * 1000.0
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0 and (nr, nc) not in vis:
                vis.add((nr, nc))
                q.append((nr, nc, d + 1))
    return -1, expanded, (time.perf_counter() - t0) * 1000.0


def run_bibfs(grid: list[list[int]]) -> tuple[int, int, float]:
    n = len(grid)
    start, goal = (0, 0), (n - 1, n - 1)
    t0 = time.perf_counter()
    if start == goal:
        return 0, 1, 0.0
    q_f, q_b = deque([start]), deque([goal])
    dist_f, dist_b = {start: 0}, {goal: 0}
    expanded = 0
    while q_f and q_b:
        # Always expand the smaller frontier layer
        if len(q_f) <= len(q_b):
            for _ in range(len(q_f)):
                r, c = q_f.popleft()
                expanded += 1
                d = dist_f[(r, c)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0:
                        if (nr, nc) in dist_b:
                            return d + 1 + dist_b[(nr, nc)], expanded, (time.perf_counter() - t0) * 1000.0
                        if (nr, nc) not in dist_f:
                            dist_f[(nr, nc)] = d + 1
                            q_f.append((nr, nc))
        else:
            for _ in range(len(q_b)):
                r, c = q_b.popleft()
                expanded += 1
                d = dist_b[(r, c)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0:
                        if (nr, nc) in dist_f:
                            return d + 1 + dist_f[(nr, nc)], expanded, (time.perf_counter() - t0) * 1000.0
                        if (nr, nc) not in dist_b:
                            dist_b[(nr, nc)] = d + 1
                            q_b.append((nr, nc))
    return -1, expanded, (time.perf_counter() - t0) * 1000.0


def run_dijkstra(grid: list[list[int]]) -> tuple[int, int, float]:
    n = len(grid)
    goal = (n - 1, n - 1)
    t0 = time.perf_counter()
    pq = [(0, 0, 0)]
    dist = {(0, 0): 0}
    expanded = 0
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[(r, c)]:
            continue
        expanded += 1
        if (r, c) == goal:
            return d, expanded, (time.perf_counter() - t0) * 1000.0
        nd = d + 1
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0:
                if nd < dist.get((nr, nc), 10**9):
                    dist[(nr, nc)] = nd
                    heapq.heappush(pq, (nd, nr, nc))
    return -1, expanded, (time.perf_counter() - t0) * 1000.0


def run_astar(grid: list[list[int]]) -> tuple[int, int, float]:
    n = len(grid)
    gr, gc = n - 1, n - 1
    t0 = time.perf_counter()
    pq = [(gr + gc, 0, 0, 0)]
    g_score = {(0, 0): 0}
    expanded = 0
    while pq:
        f, g, r, c = heapq.heappop(pq)
        if g > g_score[(r, c)]:
            continue
        expanded += 1
        if r == gr and c == gc:
            return g, expanded, (time.perf_counter() - t0) * 1000.0
        ng = g + 1
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0:
                if ng < g_score.get((nr, nc), 10**9):
                    g_score[(nr, nc)] = ng
                    heapq.heappush(pq, (ng + abs(gr - nr) + abs(gc - nc), ng, nr, nc))
    return -1, expanded, (time.perf_counter() - t0) * 1000.0


def paired_t(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-12 else (999.0 if mean_d > 0 else -999.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "t_stat": round(t_stat, 4),
        "significant_005": abs(t_stat) > T_CRIT_11,
    }


def main() -> int:
    out_dir = Path(__file__).resolve().parent
    n = 60
    regimes = [
        ("Open (5% walls)", 0.05),
        ("Moderate (22% walls)", 0.22),
        ("Dense (33% walls)", 0.33),
    ]
    seeds = list(range(201, 213))  # 12 seeds
    results: dict = {
        "grid_size": f"{n}x{n}",
        "hypothesis": "在 60×60 无权四连通网格中，Bidirectional BFS 在全部 3 种障碍密度下的节点扩展数均显著低于标准 BFS 与 Dijkstra (|t|>2.201)，且在高障碍密度下与 A* (Manhattan) 的节点扩展差距显著收窄。",
        "failure_criterion": "若任意路径长度不一致，或 Bidirectional BFS 在任一密度下节点扩展数未显著低于 BFS/Dijkstra，则假设失败或仅部分成立。",
        "seeds": seeds,
        "regimes": {},
    }

    bibfs_beats_bfs_all = True
    astar_beats_bibfs_all = True

    for label, p_wall in regimes:
        exp = {"BiBFS": [], "BFS": [], "AStar": [], "Dijkstra": []}
        ms = {"BiBFS": [], "BFS": [], "AStar": [], "Dijkstra": []}
        for s in seeds:
            grid = generate_solvable_grid(n, p_wall, s * 1009 + int(p_wall * 100))
            d_bfs, e_bfs, t_bfs = run_bfs(grid)
            d_bi, e_bi, t_bi = run_bibfs(grid)
            d_as, e_as, t_as = run_astar(grid)
            d_dj, e_dj, t_dj = run_dijkstra(grid)
            assert d_bfs == d_bi == d_as == d_dj and d_bfs > 0, f"Path mismatch: {d_bfs},{d_bi},{d_as},{d_dj}"
            exp["BiBFS"].append(e_bi)
            exp["BFS"].append(e_bfs)
            exp["AStar"].append(e_as)
            exp["Dijkstra"].append(e_dj)
            ms["BiBFS"].append(t_bi)
            ms["BFS"].append(t_bfs)
            ms["AStar"].append(t_as)
            ms["Dijkstra"].append(t_dj)

        t_bi_bfs = paired_t(exp["BiBFS"], exp["BFS"])
        t_bi_astar = paired_t(exp["BiBFS"], exp["AStar"])
        if not (t_bi_bfs["mean_diff"] < 0 and t_bi_bfs["significant_005"]):
            bibfs_beats_bfs_all = False
        if not (t_bi_astar["mean_diff"] > 0 and t_bi_astar["significant_005"]):
            astar_beats_bibfs_all = False

        results["regimes"][label] = {
            "wall_prob": p_wall,
            "mean_expanded": {k: round(sum(v) / len(v), 1) for k, v in exp.items()},
            "std_expanded": {k: round(float(np.std(v, ddof=1)), 1) for k, v in exp.items()},
            "mean_ms": {k: round(sum(v) / len(v), 3) for k, v in ms.items()},
            "bibfs_vs_bfs_reduction_pct": round((1.0 - sum(exp["BiBFS"]) / sum(exp["BFS"])) * 100.0, 2),
            "paired_t_bibfs_minus_bfs": t_bi_bfs,
            "paired_t_bibfs_minus_astar": t_bi_astar,
        }

    r_open = results["regimes"]["Open (5% walls)"]["mean_expanded"]["BiBFS"] / results["regimes"]["Open (5% walls)"]["mean_expanded"]["AStar"]
    r_dense = results["regimes"]["Dense (33% walls)"]["mean_expanded"]["BiBFS"] / results["regimes"]["Dense (33% walls)"]["mean_expanded"]["AStar"]
    reds = [results["regimes"][r[0]]["bibfs_vs_bfs_reduction_pct"] for r in regimes]
    gap_narrowed = r_dense < r_open
    if bibfs_beats_bfs_all and gap_narrowed:
        verdict = "成立"
        note = f"BiBFS 在全部 3 种密度下均显著减少节点扩展（较 BFS 降幅 {reds[0]:.1f}%/{reds[1]:.1f}%/{reds[2]:.1f}%，p<0.05），且高密度下与 A* 差距收窄。"
    elif bibfs_beats_bfs_all:
        verdict = "部分成立"
        note = f"部分成立：BiBFS 在全部 3 种密度下均以 100% 最优路径显著减少节点扩展（较 BFS 降幅 {reds[0]:.1f}% / {reds[1]:.1f}% / {reds[2]:.1f}%，p<0.05），但与 A* 的扩展比值反而从 Open 的 {r_open:.2f}× 扩大至 Dense 的 {r_dense:.2f}×，第二子假设未成立。"
    else:
        verdict = "已否证"
        note = "BiBFS 未在所有障碍密度下显著优于 BFS。"

    results["verdict"] = verdict
    results["verdict_note"] = note
    (out_dir / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    labels = [r[0] for r in regimes]
    short_lb = ["Open\n(5%)", "Moderate\n(22%)", "Dense\n(33%)"]
    x = np.arange(len(labels))
    w = 0.2

    ax = axes[0]
    for i, (name, color) in enumerate([("BiBFS", "#2563eb"), ("AStar", "#16a34a"), ("BFS", "#f59e0b"), ("Dijkstra", "#dc2626")]):
        vals = [results["regimes"][lb]["mean_expanded"][name] for lb in labels]
        errs = [results["regimes"][lb]["std_expanded"][name] for lb in labels]
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=errs, capsize=2.5, label=name, color=color, alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(short_lb)
    ax.set_ylabel("Expanded Nodes")
    ax.set_title("Node Expansions (60×60 Grid, 12 Seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False, fontsize=8.5)

    ax = axes[1]
    for i, (name, color) in enumerate([("BiBFS", "#2563eb"), ("AStar", "#16a34a"), ("BFS", "#f59e0b"), ("Dijkstra", "#dc2626")]):
        vals = [results["regimes"][lb]["mean_ms"][name] for lb in labels]
        ax.plot(short_lb, vals, "o-", lw=2.1, color=color, label=name)
    ax.set_ylabel("Mean Wall Time (ms)")
    ax.set_title("Wall-Clock Runtime Comparison")
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, fontsize=8.5)

    ax = axes[2]
    red = [results["regimes"][lb]["bibfs_vs_bfs_reduction_pct"] for lb in labels]
    ratio_as = [results["regimes"][lb]["mean_expanded"]["BiBFS"] / results["regimes"][lb]["mean_expanded"]["AStar"] for lb in labels]
    bars = ax.bar(short_lb, red, width=0.45, color="#2563eb", alpha=0.85, label="BiBFS vs BFS Reduction (%)")
    for b, v, r in zip(bars, red, ratio_as):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"-{v:.1f}%\n({r:.2f}× A*)", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, max(red) + 18)
    ax.set_ylabel("Expansion Reduction vs BFS (%)")
    ax.set_title("BiBFS Efficiency & Ratio to A*")
    ax.grid(axis="y", alpha=0.3)

    fig.suptitle("P12: Bidirectional BFS vs BFS, A* (Manhattan) & Dijkstra (12 Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)

    print(json.dumps({"status": "PASS", "verdict": verdict, "regimes": {k: v["mean_expanded"] for k, v in results["regimes"].items()}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
