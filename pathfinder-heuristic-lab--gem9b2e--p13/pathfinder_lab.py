#!/usr/bin/env python3
"""
Pathfinder Heuristic Lab (P13 - Exploratory R&D)
Controlled evaluation of Dijkstra, A* (w=1.0), Weighted A* (w=1.5, 2.5),
and exact Bidirectional A* across 3 grid topologies x 5 seeds.
"""
import argparse
import heapq
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DIRS_4 = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def manhattan(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def generate_grid(topology: str, size: int, seed: int) -> Tuple[np.ndarray, Tuple[int, int], Tuple[int, int]]:
    """Generate a guaranteed-solvable 0=free, 1=wall grid."""
    rng = np.random.default_rng(seed)
    start = (1, 1)
    goal = (size - 2, size - 2)

    for attempt in range(50):
        grid = np.zeros((size, size), dtype=np.int8)
        grid[0, :] = 1
        grid[-1, :] = 1
        grid[:, 0] = 1
        grid[:, -1] = 1

        if topology == "random_obstacles":
            mask = rng.random((size - 2, size - 2)) < 0.28
            grid[1:-1, 1:-1] = mask.astype(np.int8)
        elif topology == "bug_trap_rooms":
            # Build U-shaped concave traps facing the start and goal
            mid = size // 2
            grid[8 : size - 10, mid] = 1
            grid[8, 12 : mid + 1] = 1
            grid[size - 10, 12 : mid + 1] = 1
            # Add a second concave pocket
            q3 = int(size * 0.72)
            grid[14 : size - 6, q3] = 1
            grid[size - 6, mid + 4 : q3 + 1] = 1
            # Random scattered clutter
            clutter = rng.random((size - 2, size - 2)) < 0.08
            grid[1:-1, 1:-1] = np.maximum(grid[1:-1, 1:-1], clutter.astype(np.int8))
            # Ensure passage around traps
            grid[3:7, :] = 0
            grid[0, :] = 1
            grid[:, 0] = 1
            grid[:, -1] = 1
        elif topology == "narrow_corridors":
            # Vertical walls with single-cell offset doorways
            for col in range(6, size - 4, 6):
                grid[1:-1, col] = 1
                door = int(rng.integers(2, size - 3))
                grid[door : min(door + 2, size - 2), col] = 0
            # Light noise inside chambers
            noise = rng.random((size - 2, size - 2)) < 0.07
            grid[1:-1, 1:-1] = np.maximum(grid[1:-1, 1:-1], noise.astype(np.int8))
            for col in range(6, size - 4, 6):
                # Re-clear at least one 2-cell doorway per wall
                doors = np.where(grid[1:-1, col] == 0)[0]
                if len(doors) == 0:
                    d = int(rng.integers(2, size - 3))
                    grid[d, col] = 0
        else:
            raise ValueError(f"Unknown topology: {topology}")

        grid[start] = 0
        grid[goal] = 0
        # Verify solvability via quick BFS
        if _is_solvable(grid, start, goal):
            return grid, start, goal
    raise RuntimeError(f"Could not generate solvable grid for {topology} seed={seed}")


def _is_solvable(grid: np.ndarray, start: Tuple[int, int], goal: Tuple[int, int]) -> bool:
    h, w = grid.shape
    seen = {start}
    stack = [start]
    while stack:
        r, c = stack.pop()
        if (r, c) == goal:
            return True
        for dr, dc in DIRS_4:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr, nc] == 0 and (nr, nc) not in seen:
                seen.add((nr, nc))
                stack.append((nr, nc))
    return False


def astar(
    grid: np.ndarray,
    start: Tuple[int, int],
    goal: Tuple[int, int],
    weight: float = 1.0,
) -> Dict:
    """Weighted A* (weight=0.0 is Dijkstra, weight=1.0 is standard A*)."""
    t0 = time.perf_counter()
    h, w = grid.shape
    g_score: Dict[Tuple[int, int], int] = {start: 0}
    came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
    closed = set()
    pq = [(weight * manhattan(start, goal), 0, start)]
    expansions = 0

    while pq:
        _, g, cur = heapq.heappop(pq)
        if cur in closed:
            continue
        closed.add(cur)
        expansions += 1
        if cur == goal:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            path = _reconstruct(came_from, cur)
            return {"cost": g, "expansions": expansions, "time_ms": elapsed_ms, "path_len": len(path) - 1}
        r, c = cur
        for dr, dc in DIRS_4:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr, nc] == 0:
                nxt = (nr, nc)
                ng = g + 1
                if ng < g_score.get(nxt, 10**9):
                    g_score[nxt] = ng
                    came_from[nxt] = cur
                    f = ng + weight * manhattan(nxt, goal)
                    heapq.heappush(pq, (f, ng, nxt))

    return {"cost": None, "expansions": expansions, "time_ms": (time.perf_counter() - t0) * 1000.0, "path_len": -1}


def bidirectional_astar(
    grid: np.ndarray,
    start: Tuple[int, int],
    goal: Tuple[int, int],
) -> Dict:
    """
    Exact Bidirectional A* with consistent Manhattan heuristic and
    proper mu termination: stop when min_f_fwd >= mu and min_f_bwd >= mu
    (using average-potential consistent heuristic p_f(v) = (h_f(v) - h_b(v))/2).
    """
    t0 = time.perf_counter()
    h, w = grid.shape
    g_f: Dict[Tuple[int, int], int] = {start: 0}
    g_b: Dict[Tuple[int, int], int] = {goal: 0}
    closed_f = set()
    closed_b = set()

    def hf(u: Tuple[int, int]) -> float:
        return 0.5 * (manhattan(u, goal) - manhattan(u, start))

    def hb(u: Tuple[int, int]) -> float:
        return -hf(u)

    pq_f = [(hf(start), 0, start)]
    pq_b = [(hb(goal), 0, goal)]
    mu = 10**9
    expansions = 0

    def top_f(pq, closed):
        while pq and pq[0][2] in closed:
            heapq.heappop(pq)
        return pq[0][0] if pq else 10**9

    while pq_f and pq_b:
        tf = top_f(pq_f, closed_f)
        tb = top_f(pq_b, closed_b)
        if tf + tb >= mu:
            break

        # Expand smaller frontier
        if len(pq_f) <= len(pq_b):
            _, g, cur = heapq.heappop(pq_f)
            if cur in closed_f:
                continue
            closed_f.add(cur)
            expansions += 1
            if cur in g_b:
                mu = min(mu, g + g_b[cur])
            r, c = cur
            for dr, dc in DIRS_4:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and grid[nr, nc] == 0:
                    nxt = (nr, nc)
                    ng = g + 1
                    if ng < g_f.get(nxt, 10**9):
                        g_f[nxt] = ng
                        if nxt in g_b:
                            mu = min(mu, ng + g_b[nxt])
                        heapq.heappush(pq_f, (ng + hf(nxt), ng, nxt))
        else:
            _, g, cur = heapq.heappop(pq_b)
            if cur in closed_b:
                continue
            closed_b.add(cur)
            expansions += 1
            if cur in g_f:
                mu = min(mu, g + g_f[cur])
            r, c = cur
            for dr, dc in DIRS_4:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and grid[nr, nc] == 0:
                    nxt = (nr, nc)
                    ng = g + 1
                    if ng < g_b.get(nxt, 10**9):
                        g_b[nxt] = ng
                        if nxt in g_f:
                            mu = min(mu, ng + g_f[nxt])
                        heapq.heappush(pq_b, (ng + hb(nxt), ng, nxt))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    cost = None if mu == 10**9 else int(mu)
    return {"cost": cost, "expansions": expansions, "time_ms": elapsed_ms, "path_len": cost if cost is not None else -1}


def _reconstruct(came_from: Dict, cur: Tuple[int, int]) -> List[Tuple[int, int]]:
    path = [cur]
    while cur in came_from:
        cur = came_from[cur]
        path.append(cur)
    return path[::-1]


def run_benchmark(size: int = 64, seeds: List[int] = None) -> Dict:
    if seeds is None:
        seeds = [10, 20, 30, 40, 50]
    topologies = ["random_obstacles", "bug_trap_rooms", "narrow_corridors"]
    algos = {
        "Dijkstra": lambda g, s, t: astar(g, s, t, weight=0.0),
        "A* (w=1.0)": lambda g, s, t: astar(g, s, t, weight=1.0),
        "Weighted A* (w=1.5)": lambda g, s, t: astar(g, s, t, weight=1.5),
        "Weighted A* (w=2.5)": lambda g, s, t: astar(g, s, t, weight=2.5),
        "Bidirectional A*": lambda g, s, t: bidirectional_astar(g, s, t),
    }

    summary = {"config": {"size": size, "seeds": seeds, "topologies": topologies}, "topologies": {}}
    all_bi_exact = True
    max_w25_ratio = 0.0

    for topo in topologies:
        raw = {name: {"expansions": [], "ratios": [], "time_ms": []} for name in algos}
        for seed in seeds:
            grid, start, goal = generate_grid(topo, size, seed)
            opt = algos["Dijkstra"](grid, start, goal)
            opt_cost = opt["cost"]
            for name, fn in algos.items():
                res = opt if name == "Dijkstra" else fn(grid, start, goal)
                ratio = res["cost"] / opt_cost
                raw[name]["expansions"].append(res["expansions"])
                raw[name]["ratios"].append(ratio)
                raw[name]["time_ms"].append(res["time_ms"])
                if name == "Bidirectional A*" and res["cost"] != opt_cost:
                    all_bi_exact = False
                if name == "Weighted A* (w=2.5)":
                    max_w25_ratio = max(max_w25_ratio, ratio)

        topo_res = {}
        for name in algos:
            topo_res[name] = {
                "mean_expansions": round(float(np.mean(raw[name]["expansions"])), 1),
                "std_expansions": round(float(np.std(raw[name]["expansions"], ddof=1)), 1),
                "mean_suboptimality": round(float(np.mean(raw[name]["ratios"])), 4),
                "max_suboptimality": round(float(np.max(raw[name]["ratios"])), 4),
                "mean_time_ms": round(float(np.mean(raw[name]["time_ms"])), 2),
            }
        summary["topologies"][topo] = topo_res

    # Evaluate hypothesis metrics
    rand_a = summary["topologies"]["random_obstacles"]["A* (w=1.0)"]["mean_expansions"]
    rand_bi = summary["topologies"]["random_obstacles"]["Bidirectional A*"]["mean_expansions"]
    bi_rand_reduction = (rand_a - rand_bi) / rand_a * 100.0

    trap_a = summary["topologies"]["bug_trap_rooms"]["A* (w=1.0)"]["mean_expansions"]
    trap_w25 = summary["topologies"]["bug_trap_rooms"]["Weighted A* (w=2.5)"]["mean_expansions"]
    w25_trap_reduction = (trap_a - trap_w25) / trap_a * 100.0

    summary["hypothesis_check"] = {
        "bidirectional_exact_all_runs": all_bi_exact,
        "bidirectional_random_reduction_pct": round(bi_rand_reduction, 2),
        "weighted25_bugtrap_reduction_pct": round(w25_trap_reduction, 2),
        "weighted25_max_suboptimality": round(max_w25_ratio, 4),
        "meets_bi_exact_and_ge_30pct": all_bi_exact and (bi_rand_reduction >= 30.0),
        "meets_w25_trap_ge_50pct_and_bounded": (w25_trap_reduction >= 50.0) and (max_w25_ratio <= 1.25),
    }
    return summary


def plot_benchmark(results: Dict, out_path: Path) -> None:
    topologies = results["config"]["topologies"]
    topo_labels = ["Random Obstacles", "Bug-Trap Rooms", "Narrow Corridors"]
    algos = ["Dijkstra", "A* (w=1.0)", "Weighted A* (w=1.5)", "Weighted A* (w=2.5)", "Bidirectional A*"]
    colors = ["#64748b", "#2563eb", "#d97706", "#dc2626", "#059669"]

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), dpi=150)
    x = np.arange(len(topologies))
    width = 0.15

    for idx, (algo, col) in enumerate(zip(algos, colors)):
        vals = [results["topologies"][t][algo]["mean_expansions"] for t in topologies]
        axes[0].bar(x + (idx - 2) * width, vals, width, label=algo, color=col)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(topo_labels)
    axes[0].set_ylabel("Mean Node Expansions (Lower is Better)")
    axes[0].set_title("Search Effort by Grid Topology (64×64, 5 Seeds)", fontsize=11, fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[0].legend(fontsize=8.2)

    # Panel 2: Suboptimality ratio vs Dijkstra
    for idx, (algo, col) in enumerate(zip(algos[1:], colors[1:])):
        ratios = [results["topologies"][t][algo]["mean_suboptimality"] for t in topologies]
        axes[1].plot(topo_labels, ratios, "o-", label=algo, color=col, linewidth=2.2, markersize=7)
    axes[1].axhline(1.0, color="#0f172a", linestyle="--", linewidth=1.2, label="Exact Optimal (1.000)")
    axes[1].set_ylabel("Path Cost / Dijkstra Optimal Cost")
    axes[1].set_title("Optimality vs. Heuristic Weight Trade-off", fontsize=11, fontweight="bold")
    axes[1].set_ylim(0.98, 1.30)
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(fontsize=8.2)

    fig.suptitle(
        "Heuristic Pathfinding Benchmark: Exactness vs. Expansion Efficiency",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Pathfinder Heuristic Lab")
    parser.add_argument("--size", type=int, default=64)
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_benchmark(size=args.size)
    plot_benchmark(results, out_dir / "pathfinder_benchmark.png")
    (out_dir / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
