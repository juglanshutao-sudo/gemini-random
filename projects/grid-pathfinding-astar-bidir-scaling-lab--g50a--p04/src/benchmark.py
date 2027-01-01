"""Empirical scaling benchmark for 4 exact grid pathfinding algorithms across 3 obstacle regimes."""

import csv
import json
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.pathfinding_algos import standard_bfs, bidir_bfs, astar_manhattan, bidir_astar_manhattan

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def gen_open_grid(n: int, seed: int):
    rng = random.Random(seed)
    grid = [[0] * n for _ in range(n)]
    # Slight seed-dependent start/goal jitter near opposite corners
    sr = rng.randint(0, max(0, n // 12))
    sc = rng.randint(0, max(0, n // 12))
    gr = n - 1 - rng.randint(0, max(0, n // 12))
    gc = n - 1 - rng.randint(0, max(0, n // 12))
    return grid, (sr, sc), (gr, gc)


def gen_random_obstacles(n: int, seed: int):
    rng = random.Random(seed)
    while True:
        grid = [[1 if rng.random() < 0.25 else 0 for _ in range(n)] for _ in range(n)]
        start, goal = (1, 1), (n - 2, n - 2)
        grid[start[0]][start[1]] = 0
        grid[goal[0]][goal[1]] = 0
        if standard_bfs(grid, start, goal)[0] != -1:
            return grid, start, goal


def gen_utrap_maze(n: int, seed: int):
    """Deep concave U-shaped obstacle barrier forcing greedy heuristics to backtrack."""
    rng = random.Random(seed)
    grid = [[0] * n for _ in range(n)]
    mid_c = n // 2 + rng.randint(-2, 2)
    top_r = max(2, n // 6)
    bot_r = min(n - 3, n - n // 6)
    arm_len = max(4, n // 3)
    for r in range(top_r, bot_r + 1):
        grid[r][mid_c] = 1
    for c in range(max(1, mid_c - arm_len), mid_c + 1):
        grid[top_r][c] = 1
        grid[bot_r][c] = 1
    start = (n // 2, max(2, mid_c - arm_len // 2))
    goal = (n // 2, min(n - 2, mid_c + max(3, n // 5)))
    grid[start[0]][start[1]] = 0
    grid[goal[0]][goal[1]] = 0
    return grid, start, goal


def quartiles(vals: list[float]) -> tuple[float, float, float]:
    s = sorted(vals)
    q = statistics.quantiles(s, n=4)
    return q[0], statistics.median(s), q[2]


def run_benchmark() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    sizes = [30, 50, 80, 110, 140]
    regimes = [
        ("open_grid", "Open Obstacle-Free Grid", gen_open_grid, sizes),
        ("random_25", "Random 25% Obstacles", gen_random_obstacles, sizes),
        ("utrap_maze", "Concave U-Trap Barrier", gen_utrap_maze, sizes),
    ]
    algos = [
        ("astar", "A* (Manhattan)", astar_manhattan),
        ("bidir_astar", "Bidirectional A*", bidir_astar_manhattan),
        ("bidir_bfs", "Bidirectional BFS", bidir_bfs),
        ("standard_bfs", "Standard BFS / Dijkstra", standard_bfs),
    ]

    rows = []
    summary: dict = {}
    repeats = 5

    for reg_key, reg_label, gen_fn, szs in regimes:
        summary[reg_key] = {}
        for n in szs:
            instances = [gen_fn(n, 8100 + i * 67 + n) for i in range(5)]
            refs = [standard_bfs(g, s, t)[0] for g, s, t in instances]
            for algo_key, algo_label, fn in algos:
                t_samples = []
                exp_samples = []
                for (g, s, t), ref_d in zip(instances, refs):
                    best_t = None
                    last_exp = 0
                    for _ in range(repeats):
                        t0 = time.perf_counter()
                        d, exp = fn(g, s, t)
                        dt = (time.perf_counter() - t0) * 1000.0
                        assert d == ref_d, f"Path mismatch {algo_key} on {reg_key} n={n}: {d} != {ref_d}"
                        if best_t is None or dt < best_t:
                            best_t = dt
                        last_exp = exp
                    t_samples.append(best_t)
                    exp_samples.append(last_exp)
                p25, med, p75 = quartiles(t_samples)
                exp_med = int(statistics.median(exp_samples))
                rows.append({
                    "regime": reg_key,
                    "n": n,
                    "algorithm": algo_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(p25, 4),
                    "p75_ms": round(p75, 4),
                    "expanded_med": exp_med,
                })
                summary[reg_key].setdefault(algo_key, []).append({
                    "n": n, "median_ms": round(med, 4), "p25_ms": round(p25, 4), "p75_ms": round(p75, 4), "expanded_med": exp_med
                })

    csv_path = DATA_DIR / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "median_ms", "p25_ms", "p75_ms", "expanded_med"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "astar": ("#1f77b4", "-", "o", "A* (Manhattan)"),
        "bidir_astar": ("#2ca02c", "-.", "^", "Bidirectional A*"),
        "bidir_bfs": ("#ff7f0e", ":", "D", "Bidirectional BFS"),
        "standard_bfs": ("#d62728", "--", "s", "Standard BFS / Dijkstra"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 7.6), dpi=160, sharex="col")
    for col_idx, (reg_key, reg_label, _, szs) in enumerate(regimes):
        ax_t = axes[0, col_idx]
        ax_e = axes[1, col_idx]
        for algo_key in ("astar", "bidir_astar", "bidir_bfs", "standard_bfs"):
            pts = summary[reg_key][algo_key]
            xs = [p["n"] for p in pts]
            col, ls, mk, lbl = styles[algo_key]
            ax_t.plot(xs, [p["median_ms"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5, label=lbl)
            ax_t.fill_between(xs, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=col, alpha=0.14)
            ax_e.plot(xs, [p["expanded_med"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5)
        ax_t.set_yscale("log")
        ax_t.set_title(reg_label, fontsize=11, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_e.set_yscale("log")
        ax_e.set_xticks(szs)
        ax_e.set_xlabel("Grid Side Length (N x N)", fontsize=10)
        ax_e.grid(True, which="both", alpha=0.25)
    axes[0, 0].set_ylabel("Runtime (ms, median & IQR)", fontsize=10)
    axes[1, 0].set_ylabel("Nodes Expanded (median)", fontsize=10)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle("Exact Grid Pathfinding: Runtime & Nodes Expanded Across Obstacle Topologies (5 instances x 5 repeats)", fontsize=12.2, fontweight="bold", y=1.03)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(ASSETS_DIR / "benchmark.png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    print(f"P04 Pathfinding benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run_benchmark()
