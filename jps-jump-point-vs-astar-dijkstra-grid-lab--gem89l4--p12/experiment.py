#!/usr/bin/env python3
"""Exploratory R&D (P12): Jump Point Search (JPS) vs Octile A* vs Dijkstra on 8-Connected Grids."""
import heapq
import json
import math
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
SQRT2 = math.sqrt(2.0)

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11}

def octile(r1, c1, r2, c2):
    dr, dc = abs(r1 - r2), abs(c1 - c2)
    return (dr + dc) + (SQRT2 - 2.0) * min(dr, dc)

def passable(grid, n, r, c):
    return 0 <= r < n and 0 <= c < n and grid[r][c] == 0

def search_astar(grid, n, start, goal, use_h=True):
    # No corner cutting on diagonals
    pq = [(octile(*start, *goal) if use_h else 0.0, 0.0, start[0], start[1])]
    dist = {start: 0.0}
    expanded = 0
    while pq:
        f, g, r, c = heapq.heappop(pq)
        if g > dist.get((r, c), 1e18) + 1e-9:
            continue
        expanded += 1
        if (r, c) == goal:
            return g, expanded
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0: continue
                nr, nc = r + dr, c + dc
                if not passable(grid, n, nr, nc): continue
                if dr != 0 and dc != 0:
                    if not (passable(grid, n, r + dr, c) and passable(grid, n, r, c + dc)):
                        continue
                    ng = g + SQRT2
                else:
                    ng = g + 1.0
                if ng + 1e-9 < dist.get((nr, nc), 1e18):
                    dist[(nr, nc)] = ng
                    h = octile(nr, nc, goal[0], goal[1]) if use_h else 0.0
                    heapq.heappush(pq, (ng + h, ng, nr, nc))
    return None, expanded

def jps_jump(grid, n, r, c, dr, dc, goal):
    while True:
        nr, nc = r + dr, c + dc
        if not passable(grid, n, nr, nc):
            return None
        if dr != 0 and dc != 0:
            if not (passable(grid, n, r + dr, c) and passable(grid, n, r, c + dc)):
                return None
        if (nr, nc) == goal:
            return (nr, nc)
        # Forced neighbors check (no corner cutting)
        if dr != 0 and dc != 0:
            if jps_jump(grid, n, nr, nc, dr, 0, goal) is not None or jps_jump(grid, n, nr, nc, 0, dc, goal) is not None:
                return (nr, nc)
        elif dr != 0:
            if (passable(grid, n, nr, nc + 1) and not passable(grid, n, r, c + 1)) or \
               (passable(grid, n, nr, nc - 1) and not passable(grid, n, r, c - 1)):
                return (nr, nc)
            # Also check forward corner-cut forced neighbor
            if (passable(grid, n, nr + dr, nc + 1) and not passable(grid, n, nr, nc + 1)) or \
               (passable(grid, n, nr + dr, nc - 1) and not passable(grid, n, nr, nc - 1)):
                return (nr, nc)
        else:
            if (passable(grid, n, nr + 1, nc) and not passable(grid, n, r + 1, c)) or \
               (passable(grid, n, nr - 1, nc) and not passable(grid, n, r - 1, c)):
                return (nr, nc)
            if (passable(grid, n, nr + 1, nc + dc) and not passable(grid, n, nr + 1, nc)) or \
               (passable(grid, n, nr - 1, nc + dc) and not passable(grid, n, nr - 1, nc)):
                return (nr, nc)
        r, c = nr, nc

def jps_neighbors(grid, n, r, c, pr, pc):
    if pr is None:
        res = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0: continue
                if passable(grid, n, r + dr, c + dc):
                    if dr != 0 and dc != 0 and not (passable(grid, n, r + dr, c) and passable(grid, n, r, c + dc)):
                        continue
                    res.append((dr, dc))
        return res
    dr = 0 if r == pr else (1 if r > pr else -1)
    dc = 0 if c == pc else (1 if c > pc else -1)
    dirs = []
    if dr != 0 and dc != 0:
        if passable(grid, n, r + dr, c): dirs.append((dr, 0))
        if passable(grid, n, r, c + dc): dirs.append((0, dc))
        if passable(grid, n, r + dr, c) and passable(grid, n, r, c + dc) and passable(grid, n, r + dr, c + dc):
            dirs.append((dr, dc))
    elif dr != 0:
        if passable(grid, n, r + dr, c): dirs.append((dr, 0))
        if passable(grid, n, r, c + 1): dirs.append((0, 1))
        if passable(grid, n, r, c - 1): dirs.append((0, -1))
        if passable(grid, n, r + dr, c) and passable(grid, n, r, c + 1) and passable(grid, n, r + dr, c + 1):
            dirs.append((dr, 1))
        if passable(grid, n, r + dr, c) and passable(grid, n, r, c - 1) and passable(grid, n, r + dr, c - 1):
            dirs.append((dr, -1))
    else:
        if passable(grid, n, r, c + dc): dirs.append((0, dc))
        if passable(grid, n, r + 1, c): dirs.append((1, 0))
        if passable(grid, n, r - 1, c): dirs.append((-1, 0))
        if passable(grid, n, r, c + dc) and passable(grid, n, r + 1, c) and passable(grid, n, r + 1, c + dc):
            dirs.append((1, dc))
        if passable(grid, n, r, c + dc) and passable(grid, n, r - 1, c) and passable(grid, n, r - 1, c + dc):
            dirs.append((-1, dc))
    return dirs

def search_jps(grid, n, start, goal):
    pq = [(octile(*start, *goal), 0.0, start[0], start[1], None, None)]
    dist = {start: 0.0}
    expanded = 0
    while pq:
        f, g, r, c, pr, pc = heapq.heappop(pq)
        if g > dist.get((r, c), 1e18) + 1e-9:
            continue
        expanded += 1
        if (r, c) == goal:
            return g, expanded
        for dr, dc in jps_neighbors(grid, n, r, c, pr, pc):
            jp = jps_jump(grid, n, r, c, dr, dc, goal)
            if jp is not None:
                jr, jc = jp
                ng = g + octile(r, c, jr, jc)
                if ng + 1e-9 < dist.get((jr, jc), 1e18):
                    dist[(jr, jc)] = ng
                    heapq.heappush(pq, (ng + octile(jr, jc, goal[0], goal[1]), ng, jr, jc, r, c))
    return None, expanded

def eval_regime(seed, density, n=48, trials=8):
    rng = random.Random(seed * 31 + int(density * 100))
    j_exp = a_exp = d_exp = 0
    j_ms = a_ms = d_ms = 0.0
    solved = 0
    for _ in range(trials):
        grid = [[1 if rng.random() < density else 0 for _ in range(n)] for _ in range(n)]
        s = (rng.randint(0, 6), rng.randint(0, 6))
        g = (rng.randint(n - 7, n - 1), rng.randint(n - 7, n - 1))
        grid[s[0]][s[1]] = 0
        grid[g[0]][g[1]] = 0
        t0 = time.perf_counter(); ca, ea = search_astar(grid, n, s, g, True); ta = (time.perf_counter() - t0)*1000
        if ca is None: continue
        t0 = time.perf_counter(); cd, ed = search_astar(grid, n, s, g, False); td = (time.perf_counter() - t0)*1000
        t0 = time.perf_counter(); cj, ej = search_jps(grid, n, s, g); tj = (time.perf_counter() - t0)*1000
        assert cj is not None and abs(cj - ca) < 1e-5 and abs(cd - ca) < 1e-5, f"Cost mismatch: jps={cj}, a*={ca}, dij={cd}"
        j_exp += ej; a_exp += ea; d_exp += ed
        j_ms += tj; a_ms += ta; d_ms += td
        solved += 1
    assert solved > 0, f"No solvable grid in seed={seed} density={density}"
    return {"j_exp": j_exp/solved, "a_exp": a_exp/solved, "d_exp": d_exp/solved,
            "j_ms": j_ms/solved, "a_ms": a_ms/solved, "d_ms": d_ms/solved, "solved": solved}

def main():
    sp = [eval_regime(s, 0.10) for s in SEEDS]
    dn = [eval_regime(s, 0.30) for s in SEEDS]
    def avg(arr, k): return sum(x[k] for x in arr) / len(arr)

    sp_exp_red = 1.0 - avg(sp, "j_exp") / avg(sp, "a_exp")
    sp_ms_red = 1.0 - avg(sp, "j_ms") / avg(sp, "a_ms")
    dn_exp_red = 1.0 - avg(dn, "j_exp") / avg(dn, "a_exp")
    dn_ms_red = 1.0 - avg(dn, "j_ms") / avg(dn, "a_ms")

    t_sp_exp = paired_t([x["a_exp"] for x in sp], [x["j_exp"] for x in sp])
    t_sp_ms = paired_t([x["a_ms"] for x in sp], [x["j_ms"] for x in sp])
    t_dn_exp = paired_t([x["a_exp"] for x in dn], [x["j_exp"] for x in dn])
    t_dn_ms = paired_t([x["a_ms"] for x in dn], [x["j_ms"] for x in dn])

    sp_ok = sp_exp_red >= 0.50 and sp_ms_red >= 0.30 and t_sp_exp["significant"] and t_sp_ms["significant"]
    dn_ok = dn_exp_red >= 0.50 and dn_ms_red >= 0.30 and t_dn_ms["significant"]
    if sp_ok and dn_ok:
        verdict = "成立"
    elif sp_ok and not dn_ok:
        verdict = "有条件成立"
    elif (sp_exp_red >= 0.50 and t_sp_exp["significant"]) or dn_ok:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": len(SEEDS),
        "sparse_10pct": {k: round(avg(sp, k), 3) for k in ("j_exp","a_exp","d_exp","j_ms","a_ms","d_ms")},
        "dense_30pct": {k: round(avg(dn, k), 3) for k in ("j_exp","a_exp","d_exp","j_ms","a_ms","d_ms")},
        "sparse_exp_reduction_vs_astar": round(sp_exp_red, 4),
        "sparse_time_reduction_vs_astar": round(sp_ms_red, 4),
        "dense_exp_reduction_vs_astar": round(dn_exp_red, 4),
        "dense_time_reduction_vs_astar": round(dn_ms_red, 4),
        "t_test_sparse_exp": t_sp_exp,
        "t_test_sparse_ms": t_sp_ms,
        "t_test_dense_exp": t_dn_exp,
        "t_test_dense_ms": t_dn_ms,
        "solved_counts": {"sparse_total": sum(x["solved"] for x in sp), "dense_total": sum(x["solved"] for x in dn)},
        "verdict": verdict
    }
    with open("jps-jump-point-vs-astar-dijkstra-grid-lab--gem89l4--p12/results.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=140)
    cats = ["Sparse (10% obs)", "Dense (30% obs)"]
    x = [0, 1]; w = 0.24
    # Panel 1: Expanded Nodes
    axes[0].bar([i-w for i in x], [avg(sp,"j_exp"), avg(dn,"j_exp")], w, label="JPS", color="#10b981")
    axes[0].bar(x, [avg(sp,"a_exp"), avg(dn,"a_exp")], w, label="Octile A*", color="#3b82f6")
    axes[0].bar([i+w for i in x], [avg(sp,"d_exp"), avg(dn,"d_exp")], w, label="Dijkstra", color="#94a3b8")
    axes[0].set_xticks(x); axes[0].set_xticklabels(cats); axes[0].set_ylabel("Mean Expanded Nodes"); axes[0].set_title("Expanded Nodes (Exact Optimal Cost)")
    axes[0].legend(); axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    # Panel 2: Wall-clock ms
    axes[1].bar([i-w for i in x], [avg(sp,"j_ms"), avg(dn,"j_ms")], w, label="JPS", color="#10b981")
    axes[1].bar(x, [avg(sp,"a_ms"), avg(dn,"a_ms")], w, label="Octile A*", color="#3b82f6")
    axes[1].bar([i+w for i in x], [avg(sp,"d_ms"), avg(dn,"d_ms")], w, label="Dijkstra", color="#94a3b8")
    axes[1].set_xticks(x); axes[1].set_xticklabels(cats); axes[1].set_ylabel("Mean Runtime (ms)"); axes[1].set_title("Wall-Clock Runtime (Python)")
    axes[1].legend(); axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P12: JPS vs Octile A* & Dijkstra (48×48 Grid, 12 Seeds) — Verdict: {en_v}", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("jps-jump-point-vs-astar-dijkstra-grid-lab--gem89l4--p12/benchmark_plot.png")
    plt.close()
    print("P12 DONE:", json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
