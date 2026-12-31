#!/usr/bin/env python3
"""P12 Exploratory R&D: Simulated Annealing vs Hill Climbing, Tabu Search, and Random 2-opt on TSP."""
import argparse
import json
import math
import os
import random
import statistics
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [741201 + i * 41 for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
ALGORITHMS = ["simulated_annealing", "hill_climbing", "tabu_search", "random_2opt"]


def generate_cities(regime: str, n: int, seed: int) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    pts: List[Tuple[float, float]] = []
    if regime == "R1_Uniform_Square":
        for _ in range(n):
            pts.append((rng.uniform(0, 100), rng.uniform(0, 100)))
    elif regime == "R2_Clustered_4Islands":
        centers = [(20, 20), (80, 20), (20, 80), (80, 80)]
        for i in range(n):
            cx, cy = centers[i % 4]
            pts.append((cx + rng.gauss(0, 6.5), cy + rng.gauss(0, 6.5)))
    elif regime == "R3_Concentric_Rings":
        for i in range(n):
            ang = 2.0 * math.pi * (i / n) + rng.uniform(-0.08, 0.08)
            rad = 22.0 if i % 2 == 0 else 44.0
            rad += rng.gauss(0, 1.5)
            pts.append((50.0 + rad * math.cos(ang), 50.0 + rad * math.sin(ang)))
    else:
        raise ValueError(regime)
    return pts


def dist_matrix(pts: List[Tuple[float, float]]) -> List[List[float]]:
    n = len(pts)
    d = [[0.0] * n for _ in range(n)]
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i + 1, n):
            dij = math.hypot(xi - pts[j][0], yi - pts[j][1])
            d[i][j] = d[j][i] = dij
    return d


def tour_length(tour: List[int], d: List[List[float]]) -> float:
    n = len(tour)
    return sum(d[tour[i]][tour[(i + 1) % n]] for i in range(n))


def two_opt_delta(tour: List[int], d: List[List[float]], i: int, j: int) -> float:
    n = len(tour)
    a, b = tour[i - 1], tour[i]
    c, e = tour[j], tour[(j + 1) % n]
    return (d[a][c] + d[b][e]) - (d[a][b] + d[c][e])


def run_sa(init_tour: List[int], d: List[List[float]], budget: int, seed: int) -> Tuple[float, List[int]]:
    rng = random.Random(seed ^ 0x1111)
    n = len(init_tour)
    tour = list(init_tour)
    cur = tour_length(tour, d)
    best = cur
    best_tour = list(tour)
    t_start, t_end = 25.0, 0.08
    alpha = (t_end / t_start) ** (1.0 / max(1, budget))
    temp = t_start
    for _ in range(budget):
        i = rng.randint(1, n - 2)
        j = rng.randint(i + 1, n - 1)
        if i == 1 and j == n - 1:
            continue
        delta = two_opt_delta(tour, d, i, j)
        if delta < 0 or rng.random() < math.exp(-delta / max(temp, 1e-9)):
            tour[i:j + 1] = reversed(tour[i:j + 1])
            cur += delta
            if cur < best:
                best = cur
                best_tour = list(tour)
        temp *= alpha
    return tour_length(best_tour, d), best_tour


def run_hill_climb(init_tour: List[int], d: List[List[float]], budget: int, seed: int) -> Tuple[float, List[int]]:
    rng = random.Random(seed ^ 0x2222)
    n = len(init_tour)
    tour = list(init_tour)
    cur = tour_length(tour, d)
    best = cur
    best_tour = list(tour)
    evals = 0
    stagnant = 0
    while evals < budget:
        i = rng.randint(1, n - 2)
        j = rng.randint(i + 1, n - 1)
        if i == 1 and j == n - 1:
            evals += 1
            continue
        delta = two_opt_delta(tour, d, i, j)
        evals += 1
        if delta < -1e-9:
            tour[i:j + 1] = reversed(tour[i:j + 1])
            cur += delta
            stagnant = 0
            if cur < best:
                best = cur
                best_tour = list(tour)
        else:
            stagnant += 1
            if stagnant >= 180 and evals < budget - 100:
                # Random restart from a shuffled tour
                tour = list(range(n))
                rng.shuffle(tour)
                cur = tour_length(tour, d)
                stagnant = 0
    return tour_length(best_tour, d), best_tour


def run_tabu(init_tour: List[int], d: List[List[float]], budget: int, seed: int) -> Tuple[float, List[int]]:
    rng = random.Random(seed ^ 0x3333)
    n = len(init_tour)
    tour = list(init_tour)
    cur = tour_length(tour, d)
    best = cur
    best_tour = list(tour)
    tabu: Dict[Tuple[int, int], int] = {}
    tenure = 14
    cand_k = 20
    evals = 0
    step = 0
    while evals < budget:
        step += 1
        best_move = None
        best_delta = float("inf")
        k = min(cand_k, budget - evals)
        for _ in range(k):
            i = rng.randint(1, n - 2)
            j = rng.randint(i + 1, n - 1)
            if i == 1 and j == n - 1:
                evals += 1
                continue
            delta = two_opt_delta(tour, d, i, j)
            evals += 1
            edge_key = (min(tour[i], tour[j]), max(tour[i], tour[j]))
            is_tabu = tabu.get(edge_key, 0) > step
            if (not is_tabu or cur + delta < best - 1e-9) and delta < best_delta:
                best_delta = delta
                best_move = (i, j, edge_key)
        if best_move is not None:
            i, j, edge_key = best_move
            tour[i:j + 1] = reversed(tour[i:j + 1])
            cur += best_delta
            tabu[edge_key] = step + tenure
            if cur < best:
                best = cur
                best_tour = list(tour)
    return tour_length(best_tour, d), best_tour


def run_random_2opt(init_tour: List[int], d: List[List[float]], budget: int, seed: int) -> Tuple[float, List[int]]:
    rng = random.Random(seed ^ 0x4444)
    n = len(init_tour)
    tour = list(init_tour)
    cur = tour_length(tour, d)
    best = cur
    best_tour = list(tour)
    for _ in range(budget):
        i = rng.randint(1, n - 2)
        j = rng.randint(i + 1, n - 1)
        if i == 1 and j == n - 1:
            continue
        delta = two_opt_delta(tour, d, i, j)
        tour[i:j + 1] = reversed(tour[i:j + 1])
        cur += delta
        if cur < best:
            best = cur
            best_tour = list(tour)
    return tour_length(best_tour, d), best_tour


def paired_t_test(xs: List[float], ys: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if n > 1 else 0.0
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff_len": round(mean_d, 3),
        "t_stat": round(t_stat, 3),
        "df": n - 1,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def run_benchmark(n_cities: int = 45, budget: int = 2200) -> Dict:
    regimes = ["R1_Uniform_Square", "R2_Clustered_4Islands", "R3_Concentric_Rings"]
    summary = {}
    for regime in regimes:
        lengths: Dict[str, List[float]] = {a: [] for a in ALGORITHMS}
        for seed in SEEDS:
            pts = generate_cities(regime, n_cities, seed)
            d = dist_matrix(pts)
            rng = random.Random(seed)
            init = list(range(n_cities))
            rng.shuffle(init)
            for algo, fn in [
                ("simulated_annealing", run_sa),
                ("hill_climbing", run_hill_climb),
                ("tabu_search", run_tabu),
                ("random_2opt", run_random_2opt),
            ]:
                best_len, best_tour = fn(init, d, budget, seed)
                assert sorted(best_tour) == list(range(n_cities)), "Invalid TSP permutation"
                lengths[algo].append(best_len)
        stats_block = {
            a: {
                "mean_len": round(statistics.mean(lengths[a]), 2),
                "std_len": round(statistics.stdev(lengths[a]), 2),
            }
            for a in ALGORITHMS
        }
        paired = {
            f"sa_vs_{b}": paired_t_test(lengths["simulated_annealing"], lengths[b])
            for b in ALGORITHMS[1:]
        }
        winner = min(ALGORITHMS, key=lambda a: stats_block[a]["mean_len"])
        summary[regime] = {
            "stats": stats_block,
            "paired_t_tests": paired,
            "best_algorithm": winner,
        }

    regimes_won_all = 0
    regimes_won_any = 0
    for r in regimes:
        pt = summary[r]["paired_t_tests"]
        wins = sum(1 for v in pt.values() if v["mean_diff_len"] < 0 and v["significant_p05"])
        if wins == 3:
            regimes_won_all += 1
        if wins >= 2:
            regimes_won_any += 1
    if regimes_won_all == 3:
        verdict = "成立"
    elif regimes_won_all >= 1:
        verdict = "有条件成立"
    elif regimes_won_any >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    return {
        "project": "simulated-annealing-vs-hillclimb-tabu-random-tsp-lab--gem74w8--p12",
        "n_cities": n_cities,
        "eval_budget": budget,
        "seeds": SEEDS,
        "hypothesis": "Under equal 2-opt evaluation budget (2,200 evals), Simulated Annealing achieves strictly shorter TSP tour lengths than Hill Climbing, Tabu Search, and Random 2-opt across all 3 topologies.",
        "verdict": verdict,
        "regimes_sa_won_all": regimes_won_all,
        "regimes": summary,
    }


def make_plot(res: Dict, out_path: str) -> None:
    regimes = list(res["regimes"].keys())
    labels = ["R1: Uniform\nSquare", "R2: 4-Island\nClustered", "R3: Concentric\nRings"]
    colors = ["#2563eb", "#16a34a", "#ea580c", "#94a3b8"]
    names = ["Simulated Annealing", "Hill Climbing (Restart)", "Tabu Search", "Random 2-opt"]

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=150)
    x = list(range(len(regimes)))
    w = 0.19
    for idx, algo in enumerate(ALGORITHMS):
        means = [res["regimes"][r]["stats"][algo]["mean_len"] for r in regimes]
        stds = [res["regimes"][r]["stats"][algo]["std_len"] for r in regimes]
        offs = [xi + (idx - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, yerr=stds, capsize=3, color=colors[idx], label=names[idx], alpha=0.92)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 32, f"{m:.0f}", ha="center", va="bottom", fontsize=7.8)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Best Tour Length (Euclidean, lower is better)", fontsize=10.5)
    ax.set_title(f"P12 TSP Metaheuristics (N={res['n_cities']}, Budget={res['eval_budget']}, 12 Seeds, df=11, t_crit=2.201) — Verdict: {VERDICT_EN.get(res['verdict'], res['verdict'])}", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=9, loc="upper right", ncol=2)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if args.self_test:
        res = run_benchmark(n_cities=18, budget=300)
        print(f"P12 SELF-TEST PASS: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} regimes={len(res['regimes'])}")
        return
    res = run_benchmark(n_cities=45, budget=2200)
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(here, "benchmark_plot.png"))
    print(f"P12 BENCHMARK DONE: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} sa_won_all={res['regimes_sa_won_all']}/3")
    for r, blk in res["regimes"].items():
        s = blk["stats"]
        print(f"  {r}: best={blk['best_algorithm']} | sa={s['simulated_annealing']['mean_len']} hc={s['hill_climbing']['mean_len']} tabu={s['tabu_search']['mean_len']} rnd={s['random_2opt']['mean_len']}")


if __name__ == "__main__":
    main()
