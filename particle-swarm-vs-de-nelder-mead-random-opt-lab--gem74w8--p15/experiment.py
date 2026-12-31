#!/usr/bin/env python3
"""P15 Exploratory R&D: Particle Swarm Optimization vs Differential Evolution, Nelder-Mead, and Random Search."""
import argparse
import json
import math
import os
import random
import statistics
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [741501 + i * 47 for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
ALGORITHMS = ["pso", "differential_evolution", "nelder_mead", "random_search"]


def make_objective(regime: str, dim: int, seed: int) -> Callable[[List[float]], float]:
    rng = random.Random(seed ^ 0x9999)
    shift = [rng.uniform(-1.5, 1.5) for _ in range(dim)]
    if regime == "R1_Shifted_Sphere":
        def f(x: List[float]) -> float:
            return sum((xi - si) ** 2 for xi, si in zip(x, shift))
        return f
    if regime == "R2_Rosenbrock_Valley":
        def f(x: List[float]) -> float:
            z = [xi - si + 1.0 for xi, si in zip(x, shift)]
            return sum(100.0 * (z[i + 1] - z[i] ** 2) ** 2 + (1.0 - z[i]) ** 2 for i in range(dim - 1))
        return f
    if regime == "R3_Rastrigin_Multimodal":
        def f(x: List[float]) -> float:
            return 10.0 * dim + sum((xi - si) ** 2 - 10.0 * math.cos(2.0 * math.pi * (xi - si)) for xi, si in zip(x, shift))
        return f
    raise ValueError(regime)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def run_pso(fn: Callable[[List[float]], float], dim: int, lo: float, hi: float, budget: int, seed: int) -> float:
    rng = random.Random(seed ^ 0x1001)
    pop = 24
    iters = budget // pop
    pos = [[rng.uniform(lo, hi) for _ in range(dim)] for _ in range(pop)]
    vel = [[rng.uniform(-0.5, 0.5) for _ in range(dim)] for _ in range(pop)]
    pbest = [list(p) for p in pos]
    pbest_val = [fn(p) for p in pos]
    g_idx = min(range(pop), key=lambda i: pbest_val[i])
    gbest = list(pbest[g_idx])
    gbest_val = pbest_val[g_idx]
    c1, c2 = 1.49445, 1.49445
    for it in range(1, iters):
        w = 0.78 - 0.38 * (it / max(1, iters - 1))
        for i in range(pop):
            for d in range(dim):
                r1, r2 = rng.random(), rng.random()
                vel[i][d] = w * vel[i][d] + c1 * r1 * (pbest[i][d] - pos[i][d]) + c2 * r2 * (gbest[d] - pos[i][d])
                vel[i][d] = clamp(vel[i][d], -(hi - lo) * 0.25, (hi - lo) * 0.25)
                pos[i][d] = clamp(pos[i][d] + vel[i][d], lo, hi)
            val = fn(pos[i])
            if val < pbest_val[i]:
                pbest_val[i] = val
                pbest[i] = list(pos[i])
                if val < gbest_val:
                    gbest_val = val
                    gbest = list(pos[i])
    return gbest_val


def run_de(fn: Callable[[List[float]], float], dim: int, lo: float, hi: float, budget: int, seed: int) -> float:
    rng = random.Random(seed ^ 0x2002)
    pop = 24
    iters = budget // pop
    X = [[rng.uniform(lo, hi) for _ in range(dim)] for _ in range(pop)]
    F_vals = [fn(x) for x in X]
    best = min(F_vals)
    F_mut, CR = 0.65, 0.85
    for _ in range(1, iters):
        for i in range(pop):
            idxs = [j for j in range(pop) if j != i]
            a, b, c = rng.sample(idxs, 3)
            j_rand = rng.randrange(dim)
            trial = [
                clamp(X[a][d] + F_mut * (X[b][d] - X[c][d]), lo, hi)
                if (rng.random() < CR or d == j_rand) else X[i][d]
                for d in range(dim)
            ]
            val = fn(trial)
            if val <= F_vals[i]:
                X[i] = trial
                F_vals[i] = val
                if val < best:
                    best = val
    return best


def run_nelder_mead(fn: Callable[[List[float]], float], dim: int, lo: float, hi: float, budget: int, seed: int) -> float:
    rng = random.Random(seed ^ 0x3003)
    evals = 0
    best_overall = float("inf")

    def eval_pt(x: List[float]) -> float:
        nonlocal evals, best_overall
        xc = [clamp(v, lo, hi) for v in x]
        v = fn(xc)
        evals += 1
        if v < best_overall:
            best_overall = v
        return v

    # Multi-start Nelder-Mead within equal budget
    while evals + dim + 2 <= budget:
        x0 = [rng.uniform(lo * 0.7, hi * 0.7) for _ in range(dim)]
        simplex = [x0]
        for d in range(dim):
            pt = list(x0)
            pt[d] = clamp(pt[d] + 0.8, lo, hi)
            simplex.append(pt)
        vals = [eval_pt(p) for p in simplex]
        local_steps = 0
        while evals + 3 <= budget and local_steps < 160:
            local_steps += 1
            order = sorted(range(dim + 1), key=lambda i: vals[i])
            simplex = [simplex[i] for i in order]
            vals = [vals[i] for i in order]
            if vals[-1] - vals[0] < 1e-9:
                break
            centroid = [sum(simplex[i][d] for i in range(dim)) / dim for d in range(dim)]
            xr = [clamp(centroid[d] + 1.0 * (centroid[d] - simplex[-1][d]), lo, hi) for d in range(dim)]
            fr = eval_pt(xr)
            if vals[0] <= fr < vals[-2]:
                simplex[-1], vals[-1] = xr, fr
            elif fr < vals[0]:
                xe = [clamp(centroid[d] + 2.0 * (xr[d] - centroid[d]), lo, hi) for d in range(dim)]
                fe = eval_pt(xe)
                if fe < fr:
                    simplex[-1], vals[-1] = xe, fe
                else:
                    simplex[-1], vals[-1] = xr, fr
            else:
                xc = [clamp(centroid[d] + 0.5 * (simplex[-1][d] - centroid[d]), lo, hi) for d in range(dim)]
                fc = eval_pt(xc)
                if fc < vals[-1]:
                    simplex[-1], vals[-1] = xc, fc
                else:
                    for i in range(1, dim + 1):
                        if evals >= budget:
                            break
                        simplex[i] = [simplex[0][d] + 0.5 * (simplex[i][d] - simplex[0][d]) for d in range(dim)]
                        vals[i] = eval_pt(simplex[i])
    return best_overall


def run_random_search(fn: Callable[[List[float]], float], dim: int, lo: float, hi: float, budget: int, seed: int) -> float:
    rng = random.Random(seed ^ 0x4004)
    best = float("inf")
    for _ in range(budget):
        x = [rng.uniform(lo, hi) for _ in range(dim)]
        v = fn(x)
        if v < best:
            best = v
    return best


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
        "mean_diff_obj": round(mean_d, 10) if abs(mean_d) < 1e-4 else round(mean_d, 5),
        "t_stat": round(t_stat, 3),
        "df": n - 1,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def run_benchmark(dim: int = 6, budget: int = 2400) -> Dict:
    regimes = ["R1_Shifted_Sphere", "R2_Rosenbrock_Valley", "R3_Rastrigin_Multimodal"]
    lo, hi = -5.12, 5.12
    summary = {}
    for regime in regimes:
        vals: Dict[str, List[float]] = {a: [] for a in ALGORITHMS}
        for seed in SEEDS:
            fn = make_objective(regime, dim, seed)
            vals["pso"].append(run_pso(fn, dim, lo, hi, budget, seed))
            vals["differential_evolution"].append(run_de(fn, dim, lo, hi, budget, seed))
            vals["nelder_mead"].append(run_nelder_mead(fn, dim, lo, hi, budget, seed))
            vals["random_search"].append(run_random_search(fn, dim, lo, hi, budget, seed))
        stats_block = {
            a: {
                "mean_obj": round(statistics.mean(vals[a]), 5),
                "std_obj": round(statistics.stdev(vals[a]), 5),
                "median_obj": round(statistics.median(vals[a]), 5),
            }
            for a in ALGORITHMS
        }
        paired = {
            f"pso_vs_{b}": paired_t_test(vals["pso"], vals[b])
            for b in ALGORITHMS[1:]
        }
        winner = min(ALGORITHMS, key=lambda a: stats_block[a]["mean_obj"])
        summary[regime] = {
            "stats": stats_block,
            "paired_t_tests": paired,
            "best_algorithm": winner,
        }

    regimes_won_all = 0
    regimes_won_2 = 0
    for r in regimes:
        pt = summary[r]["paired_t_tests"]
        wins = sum(1 for v in pt.values() if v["t_stat"] < -T_CRIT_DF11 and v["significant_p05"])
        if wins == 3:
            regimes_won_all += 1
        if wins >= 2:
            regimes_won_2 += 1
    if regimes_won_all == 3:
        verdict = "成立"
    elif regimes_won_all >= 1:
        verdict = "有条件成立"
    elif regimes_won_2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    return {
        "project": "particle-swarm-vs-de-nelder-mead-random-opt-lab--gem74w8--p15",
        "dimension": dim,
        "fe_budget": budget,
        "seeds": SEEDS,
        "hypothesis": "Under equal function evaluation budget (FE=2,400, D=6), Particle Swarm Optimization achieves strictly lower objective error than Differential Evolution, Nelder-Mead, and Random Search across Sphere, Rosenbrock, and Rastrigin.",
        "verdict": verdict,
        "regimes_pso_won_all": regimes_won_all,
        "regimes": summary,
    }


def make_plot(res: Dict, out_path: str) -> None:
    regimes = list(res["regimes"].keys())
    labels = ["R1: Shifted\nSphere", "R2: Rosenbrock\nValley", "R3: Rastrigin\nMultimodal"]
    colors = ["#2563eb", "#16a34a", "#ea580c", "#64748b"]
    names = ["PSO", "Differential Evolution", "Nelder-Mead (Restart)", "Random Search"]

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=150)
    x = list(range(len(regimes)))
    w = 0.19
    eps = 1e-6
    for idx, algo in enumerate(ALGORITHMS):
        means = [max(res["regimes"][r]["stats"][algo]["mean_obj"], eps) for r in regimes]
        offs = [xi + (idx - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, color=colors[idx], label=names[idx], alpha=0.92)
        for b, m in zip(bars, means):
            lbl = "<1e-6" if m <= eps * 1.01 else (f"{m:.1e}" if m < 0.01 else f"{m:.2f}")
            ax.text(b.get_x() + b.get_width() / 2, m * 1.18, lbl, ha="center", va="bottom", fontsize=7.0, rotation=22)

    ax.set_yscale("log")
    ax.set_ylim(1e-7, max(2500.0, ax.get_ylim()[1] * 5.0))
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Mean Objective Error (log scale, lower is better)", fontsize=10.5)
    ax.set_title(f"P15 Black-Box Optimization (D={res['dimension']}, FE={res['fe_budget']}, 12 Seeds, df=11, t_crit=2.201) — Verdict: {VERDICT_EN.get(res['verdict'], res['verdict'])}", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=9, loc="upper left", ncol=2)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if args.self_test:
        res = run_benchmark(dim=4, budget=400)
        print(f"P15 SELF-TEST PASS: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} regimes={len(res['regimes'])}")
        return
    res = run_benchmark(dim=6, budget=2400)
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(here, "benchmark_plot.png"))
    print(f"P15 BENCHMARK DONE: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} pso_won_all={res['regimes_pso_won_all']}/3")
    for r, blk in res["regimes"].items():
        s = blk["stats"]
        print(f"  {r}: best={blk['best_algorithm']} | pso={s['pso']['mean_obj']} de={s['differential_evolution']['mean_obj']} nm={s['nelder_mead']['mean_obj']} rnd={s['random_search']['mean_obj']}")


if __name__ == "__main__":
    main()
