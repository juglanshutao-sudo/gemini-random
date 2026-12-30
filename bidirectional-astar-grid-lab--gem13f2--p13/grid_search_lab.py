#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Grid Pathfinding — Dijkstra vs A* (Octile) vs Bidirectional A* vs Weighted A* (w=1.5).

Preregistered Hypotheses:
- H1 (Optimal Node-Expansion Savings on Random-Obstacle Grids): Across 12 64×64 8-connected grids (25% random
  obstacles), A* (Octile) expands >= 50% fewer nodes than Dijkstra while guaranteeing exact optimality (0%
  suboptimality), and Bidirectional A* further cuts node expansions by >= 25% vs unidirectional A*.
- H2 (Speed vs Suboptimality Trade-Off on Multi-Room Corridor Maps): On 12 64×64 4-room narrow-doorway maps,
  Weighted A* (w=1.5) cuts node expansions by >= 40% vs standard A* while keeping path suboptimality <= 5%.

V3 Upgrades:
- Enables node re-opening in Weighted A* (weight > 1.0) so theoretical w-suboptimality bound holds strictly.
- Logs max_suboptimality_pct per method/map and per-seed bidir_win_rate_pct alongside mean statistics.
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DIRS = [
    (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
    (-1, -1, math.sqrt(2.0)), (-1, 1, math.sqrt(2.0)),
    (1, -1, math.sqrt(2.0)), (1, 1, math.sqrt(2.0)),
]


def octile(a: tuple[int, int], b: tuple[int, int]) -> float:
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dx + dy) + (math.sqrt(2.0) - 2.0) * min(dx, dy)


def neighbors(grid: np.ndarray, r: int, c: int):
    H, W = grid.shape
    for dr, dc, cost in DIRS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < H and 0 <= nc < W and grid[nr, nc] == 0:
            if dr != 0 and dc != 0 and (grid[r + dr, c] == 1 or grid[r, c + dc] == 1):
                continue  # prevent corner cutting
            yield (nr, nc), cost


def astar_search(grid: np.ndarray, start: tuple[int, int], goal: tuple[int, int], weight: float = 1.0) -> tuple[float, int]:
    """A* / Dijkstra (w=0) / Weighted A* (w>1 with node re-opening for strict w-suboptimality)."""
    g = {start: 0.0}
    pq = [(weight * octile(start, goal), 0.0, start)]
    closed: set[tuple[int, int]] = set()
    allow_reopen = weight > 1.0
    expanded = 0
    while pq:
        _, cur_g, u = heapq.heappop(pq)
        if cur_g > g.get(u, float("inf")) + 1e-12:
            continue  # stale heap entry
        if not allow_reopen and u in closed:
            continue
        closed.add(u)
        expanded += 1
        if u == goal:
            return cur_g, expanded
        for v, cost in neighbors(grid, u[0], u[1]):
            if not allow_reopen and v in closed:
                continue
            ng = cur_g + cost
            if ng < g.get(v, float("inf")) - 1e-12:
                g[v] = ng
                f = ng + (weight * octile(v, goal) if weight > 0 else 0.0)
                heapq.heappush(pq, (f, ng, v))
    return float("inf"), expanded


def bidir_astar_search(grid: np.ndarray, start: tuple[int, int], goal: tuple[int, int]) -> tuple[float, int]:
    """Consistent Bidirectional A* with exact lower-bound stopping mu <= min_f_fwd + min_f_bwd (via average potential)."""
    def pf(v): return 0.5 * (octile(v, goal) - octile(v, start))
    def pb(v): return -pf(v)

    gf, gb = {start: 0.0}, {goal: 0.0}
    pq_f = [(pf(start), 0.0, start)]
    pq_b = [(pb(goal), 0.0, goal)]
    cf, cb = set(), set()
    mu = float("inf")
    expanded = 0

    while pq_f and pq_b:
        if pq_f[0][0] + pq_b[0][0] >= mu - 1e-9:
            break
        if pq_f[0][0] <= pq_b[0][0]:
            _, cur_g, u = heapq.heappop(pq_f)
            if u in cf:
                continue
            cf.add(u)
            expanded += 1
            if u in gb and cur_g + gb[u] < mu:
                mu = cur_g + gb[u]
            for v, cost in neighbors(grid, u[0], u[1]):
                if v in cf:
                    continue
                ng = cur_g + cost
                if ng < gf.get(v, float("inf")):
                    gf[v] = ng
                    if v in gb and ng + gb[v] < mu:
                        mu = ng + gb[v]
                    heapq.heappush(pq_f, (ng + pf(v), ng, v))
        else:
            _, cur_g, u = heapq.heappop(pq_b)
            if u in cb:
                continue
            cb.add(u)
            expanded += 1
            if u in gf and cur_g + gf[u] < mu:
                mu = cur_g + gf[u]
            for v, cost in neighbors(grid, u[0], u[1]):
                if v in cb:
                    continue
                ng = cur_g + cost
                if ng < gb.get(v, float("inf")):
                    gb[v] = ng
                    if v in gf and ng + gf[v] < mu:
                        mu = ng + gf[v]
                    heapq.heappush(pq_b, (ng + pb(v), ng, v))
    return mu, expanded


def make_random_grid(size: int, density: float, rng: np.random.Generator) -> np.ndarray:
    g = (rng.random((size, size)) < density).astype(np.int8)
    g[:3, :3] = 0
    g[-3:, -3:] = 0
    return g


def make_rooms_grid(size: int, rng: np.random.Generator) -> np.ndarray:
    g = np.zeros((size, size), dtype=np.int8)
    mid = size // 2
    g[mid, :] = 1
    g[:, mid] = 1
    for r in (int(rng.integers(4, mid - 4)), int(rng.integers(mid + 4, size - 4))):
        g[r - 1 : r + 2, mid] = 0
    for c in (int(rng.integers(4, mid - 4)), int(rng.integers(mid + 4, size - 4))):
        g[mid, c - 1 : c + 2] = 0
    pillars = (rng.random((size, size)) < 0.08).astype(np.int8)
    g = np.maximum(g, pillars)
    g[:4, :4] = 0
    g[-4:, -4:] = 0
    return g


def run_experiment(n_seeds: int = 12) -> dict:
    size = 64
    start, goal = (1, 1), (size - 2, size - 2)
    maps = ["random_obstacles", "multi_room_corridors"]
    methods = ["Dijkstra", "AStar", "Bidir_AStar", "Weighted_AStar_1.5"]
    raw_exp = {mp: {m: [] for m in methods} for mp in maps}
    raw_sub = {mp: {m: [] for m in methods} for mp in maps}

    for seed in range(n_seeds):
        rng_r = np.random.default_rng(131300 + seed)
        while True:
            gr = make_random_grid(size, 0.25, rng_r)
            opt_r, _ = astar_search(gr, start, goal, weight=1.0)
            if math.isfinite(opt_r):
                break
        rng_m = np.random.default_rng(231300 + seed)
        while True:
            gm = make_rooms_grid(size, rng_m)
            opt_m, _ = astar_search(gm, start, goal, weight=1.0)
            if math.isfinite(opt_m):
                break

        for mp, grid in [("random_obstacles", gr), ("multi_room_corridors", gm)]:
            c_dij, e_dij = astar_search(grid, start, goal, weight=0.0)
            c_as, e_as = astar_search(grid, start, goal, weight=1.0)
            c_bi, e_bi = bidir_astar_search(grid, start, goal)
            c_wa, e_wa = astar_search(grid, start, goal, weight=1.5)
            for m, cost, exp in [
                ("Dijkstra", c_dij, e_dij),
                ("AStar", c_as, e_as),
                ("Bidir_AStar", c_bi, e_bi),
                ("Weighted_AStar_1.5", c_wa, e_wa),
            ]:
                raw_exp[mp][m].append(exp)
                raw_sub[mp][m].append(max(0.0, (cost - c_dij) / c_dij * 100.0))

    summary: dict = {"config": {"n_seeds": n_seeds, "grid_size": size}, "maps": {}}
    for mp in maps:
        summary["maps"][mp] = {
            m: {
                "mean_expanded": round(float(np.mean(raw_exp[mp][m])), 1),
                "std_expanded": round(float(np.std(raw_exp[mp][m], ddof=1)), 1),
                "mean_suboptimality_pct": round(float(np.mean(raw_sub[mp][m])), 4),
                "max_suboptimality_pct": round(float(np.max(raw_sub[mp][m])), 4),
            }
            for m in methods
        }

    r_dij = summary["maps"]["random_obstacles"]["Dijkstra"]["mean_expanded"]
    r_as = summary["maps"]["random_obstacles"]["AStar"]["mean_expanded"]
    r_bi = summary["maps"]["random_obstacles"]["Bidir_AStar"]["mean_expanded"]
    m_as = summary["maps"]["multi_room_corridors"]["AStar"]["mean_expanded"]
    m_wa = summary["maps"]["multi_room_corridors"]["Weighted_AStar_1.5"]["mean_expanded"]

    bidir_wins_rand = sum(
        1 for bi, uni in zip(raw_exp["random_obstacles"]["Bidir_AStar"], raw_exp["random_obstacles"]["AStar"]) if bi < uni
    )
    bidir_wins_rooms = sum(
        1 for bi, uni in zip(raw_exp["multi_room_corridors"]["Bidir_AStar"], raw_exp["multi_room_corridors"]["AStar"]) if bi < uni
    )

    summary["derived"] = {
        "h1_astar_exp_cut_vs_dijkstra_pct": round((1.0 - r_as / r_dij) * 100.0, 2),
        "h1_bidir_exp_cut_vs_astar_pct": round((1.0 - r_bi / r_as) * 100.0, 2),
        "h1_astar_suboptimality_pct": summary["maps"]["random_obstacles"]["AStar"]["mean_suboptimality_pct"],
        "h2_wastar_exp_cut_vs_astar_rooms_pct": round((1.0 - m_wa / m_as) * 100.0, 2),
        "h2_wastar_suboptimality_rooms_pct": summary["maps"]["multi_room_corridors"]["Weighted_AStar_1.5"]["mean_suboptimality_pct"],
        "diag_wastar_max_suboptimality_rooms_pct": summary["maps"]["multi_room_corridors"]["Weighted_AStar_1.5"]["max_suboptimality_pct"],
        "diag_bidir_win_rate_random_pct": round(bidir_wins_rand / n_seeds * 100.0, 1),
        "diag_bidir_win_rate_rooms_pct": round(bidir_wins_rooms / n_seeds * 100.0, 1),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    maps = ["random_obstacles", "multi_room_corridors"]
    m_lbl = ["Random Obstacles\n(64×64, 25% wall)", "Multi-Room Corridors\n(64×64, 4 doorways)"]
    methods = [
        ("Dijkstra", "#94a3b8", "Dijkstra"),
        ("AStar", "#2563eb", "A* (Octile)"),
        ("Bidir_AStar", "#16a34a", "Bidirectional A*"),
        ("Weighted_AStar_1.5", "#f59e0b", "Weighted A* (w=1.5)"),
    ]
    x = np.arange(len(maps))
    w = 0.20
    fig, ax = plt.subplots(figsize=(10.4, 4.9), dpi=140)
    max_y = 0.0
    for idx, (m, col, lbl) in enumerate(methods):
        ys = [summary["maps"][mp][m]["mean_expanded"] for mp in maps]
        es = [summary["maps"][mp][m]["std_expanded"] for mp in maps]
        subs = [summary["maps"][mp][m]["mean_suboptimality_pct"] for mp in maps]
        max_y = max(max_y, max(y + e for y, e in zip(ys, es)))
        bars = ax.bar(x + (idx - 1.5) * w, ys, w, yerr=es, capsize=2.5, color=col, label=lbl)
        for b, y, e, s in zip(bars, ys, es, subs):
            txt = f"{y:.0f}" + (f"\n(+{s:.1f}%)" if s > 0.05 else "")
            ax.text(b.get_x() + b.get_width() / 2.0, y + e + max_y * 0.02, txt, ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax.set_ylim(0, max_y * 1.25)
    ax.set_xticks(x)
    ax.set_xticklabels(m_lbl)
    ax.set_ylabel("Mean Expanded Grid Nodes")
    ax.set_title("Grid Pathfinding Efficiency: Dijkstra vs A* vs Bidirectional A* vs Weighted A* (12 Seeds, V3)", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.3)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(0)
    g = make_random_grid(24, 0.2, rng)
    cd, ed = astar_search(g, (1, 1), (22, 22), weight=0.0)
    ca, ea = astar_search(g, (1, 1), (22, 22), weight=1.0)
    cb, eb = bidir_astar_search(g, (1, 1), (22, 22))
    cw, ew = astar_search(g, (1, 1), (22, 22), weight=1.5)
    assert abs(cd - ca) < 1e-9 and abs(cd - cb) < 1e-9 and ea <= ed
    assert cw <= 1.5 * cd + 1e-9
    print(f"grid_search_lab self-test: PASS (opt={cd:.3f}, expanded: Dij={ed}, A*={ea}, Bidir={eb}, WA*1.5={ew} cost={cw:.3f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
