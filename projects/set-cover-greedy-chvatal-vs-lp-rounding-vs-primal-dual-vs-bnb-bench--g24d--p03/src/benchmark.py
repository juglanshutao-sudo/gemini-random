import json, math, time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_random_instance(n_elem: int, n_sets: int, density: float, rng: np.random.Generator):
    sets = []
    covered = np.zeros(n_elem, dtype=bool)
    for _ in range(n_sets):
        s = set(np.where(rng.random(n_elem) < density)[0].tolist())
        if not s:
            s.add(int(rng.integers(0, n_elem)))
        sets.append(s)
        for e in s:
            covered[e] = True
    for e in np.where(~covered)[0]:
        sets[int(rng.integers(0, n_sets))].add(int(e))
    costs = rng.uniform(1.0, 10.0, size=n_sets).tolist()
    return n_elem, sets, costs


def generate_chvatal_adversarial(k: int = 20):
    # Classic tight H_k example: singletons of cost 1/(k-i) and one full set of cost 1.005
    sets = [{i} for i in range(k)] + [set(range(k))]
    costs = [1.0 / (k - i) for i in range(k)] + [1.005]
    return k, sets, costs


def _check_feasible(n_elem: int, sets: list, costs: list):
    if any(c < 0 for c in costs):
        raise ValueError("Set cover costs must be non-negative")
    cov = set().union(*sets) if sets else set()
    if len(cov) < n_elem:
        raise ValueError("Set cover instance is infeasible")


def _prune_redundant(n_elem: int, sets: list, costs: list, chosen: list) -> list:
    chosen_set = set(chosen)
    for j in sorted(list(chosen_set), key=lambda x: costs[x], reverse=True):
        other = chosen_set - {j}
        if other and len(set().union(*(sets[k] for k in other))) == n_elem:
            chosen_set = other
    return sorted(chosen_set)


def solve_greedy_chvatal(n_elem: int, sets: list, costs: list, prune: bool = False):
    _check_feasible(n_elem, sets, costs)
    uncovered = set(range(n_elem))
    chosen = []
    while uncovered:
        best_idx = -1
        best_ratio = float("inf")
        for idx, s in enumerate(sets):
            gain = len(s & uncovered)
            if gain > 0:
                ratio = costs[idx] / gain
                if ratio < best_ratio:
                    best_ratio = ratio
                    best_idx = idx
        if best_idx < 0:
            raise ValueError("Uncovered element cannot be covered")
        chosen.append(best_idx)
        uncovered -= sets[best_idx]
    if prune:
        chosen = _prune_redundant(n_elem, sets, costs, chosen)
    return chosen, sum(costs[i] for i in chosen)


def solve_primal_dual(n_elem: int, sets: list, costs: list):
    _check_feasible(n_elem, sets, costs)
    rem_cost = list(costs)
    chosen = []
    uncovered = set(range(n_elem))
    elem_to_sets = [[] for _ in range(n_elem)]
    for idx, s in enumerate(sets):
        for e in s:
            elem_to_sets[e].append(idx)
    while uncovered:
        e = min(uncovered)
        cand = elem_to_sets[e]
        delta = min(rem_cost[i] for i in cand)
        for i in cand:
            rem_cost[i] -= delta
            if rem_cost[i] <= 1e-12 and i not in chosen:
                chosen.append(i)
                uncovered -= sets[i]
    final = _prune_redundant(n_elem, sets, costs, chosen)
    return final, sum(costs[i] for i in final)


def solve_lp_relaxation(n_elem: int, sets: list, costs: list):
    m = len(sets)
    A = np.zeros((n_elem, m), dtype=np.float64)
    for j, s in enumerate(sets):
        for e in s:
            A[e, j] = -1.0
    res = linprog(c=np.array(costs), A_ub=A, b_ub=-np.ones(n_elem), bounds=(0.0, 1.0), method="highs")
    if not res.success:
        raise ValueError(f"LP relaxation failed: {res.message}")
    return float(res.fun), np.clip(res.x, 0.0, 1.0)


def solve_lp_rounding(n_elem: int, sets: list, costs: list, seed: int = 0, n_trials: int = 1):
    _check_feasible(n_elem, sets, costs)
    _, x = solve_lp_relaxation(n_elem, sets, costs)
    rng = np.random.default_rng(seed)
    rounds = max(1, int(math.ceil(math.log(max(n_elem, 2)))))
    best_chosen, best_cost = None, float("inf")
    m = len(sets)
    for _ in range(n_trials):
        chosen_set = set()
        for _r in range(rounds):
            chosen_set.update(np.where(rng.random(m) < x)[0].tolist())
        uncovered = set(range(n_elem))
        for j in chosen_set:
            uncovered -= sets[j]
        while uncovered:
            best_j = min(
                (j for j in range(m) if len(sets[j] & uncovered) > 0),
                key=lambda j: costs[j] / len(sets[j] & uncovered),
            )
            chosen_set.add(best_j)
            uncovered -= sets[best_j]
        final = _prune_redundant(n_elem, sets, costs, list(chosen_set))
        c = sum(costs[j] for j in final)
        if c < best_cost:
            best_cost, best_chosen = c, final
    return best_chosen, best_cost


def solve_exact_bnb(n_elem: int, sets: list, costs: list):
    _check_feasible(n_elem, sets, costs)
    lp_lb, _ = solve_lp_relaxation(n_elem, sets, costs)
    full_mask = (1 << n_elem) - 1
    masks = []
    for s in sets:
        mk = 0
        for e in s:
            mk |= (1 << e)
        masks.append(mk)
    order = sorted(range(len(sets)), key=lambda i: costs[i] / max(1, len(sets[i])))
    best_sol, best_cost = solve_greedy_chvatal(n_elem, sets, costs, prune=True)
    if best_cost <= lp_lb + 1e-9:
        return best_sol, best_cost, lp_lb

    elem_sets = [[] for _ in range(n_elem)]
    for i in order:
        for e in sets[i]:
            elem_sets[e].append(i)

    def dfs(cov_mask: int, cur_cost: float, cur_sol: list):
        nonlocal best_cost, best_sol
        if cur_cost >= best_cost - 1e-9:
            return
        if cov_mask == full_mask:
            best_cost, best_sol = cur_cost, list(cur_sol)
            return
        uncov_mask = full_mask ^ cov_mask
        best_e, best_len = -1, 10**9
        for e in range(n_elem):
            if (uncov_mask >> e) & 1:
                ln = len(elem_sets[e])
                if ln < best_len:
                    best_len, best_e = ln, e
        min_step = min(costs[i] for i in elem_sets[best_e])
        if cur_cost + min_step >= best_cost - 1e-9:
            return
        for i in elem_sets[best_e]:
            cur_sol.append(i)
            dfs(cov_mask | masks[i], cur_cost + costs[i], cur_sol)
            cur_sol.pop()

    dfs(0, 0.0, [])
    return best_sol, best_cost, lp_lb


def verify_cover(n_elem: int, sets: list, chosen: list) -> bool:
    cov = set()
    for i in chosen:
        cov |= sets[i]
    return len(cov) == n_elem


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139, 151, 163, 179, 191, 199)):
    regimes = [
        {"name": "sparse_random", "type": "random", "n_elem": 26, "n_sets": 34, "density": 0.18},
        {"name": "medium_random", "type": "random", "n_elem": 28, "n_sets": 36, "density": 0.28},
        {"name": "dense_random", "type": "random", "n_elem": 28, "n_sets": 36, "density": 0.42},
        {"name": "chvatal_adversarial", "type": "chvatal", "n_elem": 20},
    ]
    methods = ["Greedy-Chvatal", "LP-Rounding-1x", "Primal-Dual", "Exact-BnB"]
    results = {}

    for reg in regimes:
        stats = {m: {"ratio": [], "ms": []} for m in methods}
        gaps = []
        use_seeds = seeds if reg["type"] == "random" else (11,)
        for seed in use_seeds:
            rng = np.random.default_rng(seed)
            if reg["type"] == "random":
                n_elem, sets, costs = generate_random_instance(reg["n_elem"], reg["n_sets"], reg["density"], rng)
            else:
                n_elem, sets, costs = generate_chvatal_adversarial(reg["n_elem"])

            t0 = time.perf_counter()
            opt_sol, opt_cost, lp_lb = solve_exact_bnb(n_elem, sets, costs)
            opt_ms = (time.perf_counter() - t0) * 1000.0
            assert verify_cover(n_elem, sets, opt_sol)
            stats["Exact-BnB"]["ratio"].append(1.0)
            stats["Exact-BnB"]["ms"].append(opt_ms)
            gaps.append(opt_cost / max(lp_lb, 1e-12))

            for m, fn in [
                ("Greedy-Chvatal", lambda: solve_greedy_chvatal(n_elem, sets, costs, prune=True)),
                ("LP-Rounding-1x", lambda: solve_lp_rounding(n_elem, sets, costs, seed=seed, n_trials=1)),
                ("Primal-Dual", lambda: solve_primal_dual(n_elem, sets, costs)),
            ]:
                t0 = time.perf_counter()
                sol, cost = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert verify_cover(n_elem, sets, sol)
                stats[m]["ratio"].append(cost / opt_cost)
                stats[m]["ms"].append(dt_ms)

        results[reg["name"]] = {
            "lp_integrality_gap_mean": round(float(np.mean(gaps)), 4),
            "deterministic": reg["type"] == "chvatal",
            "methods": {
                m: {
                    "approx_ratio_mean": round(float(np.mean(v["ratio"])), 4),
                    "approx_ratio_min": round(float(np.min(v["ratio"])), 4),
                    "approx_ratio_max": round(float(np.max(v["ratio"])), 4),
                    "runtime_median_ms": round(float(np.median(v["ms"])), 3),
                }
                for m, v in stats.items()
            },
        }
    return results, list(seeds)


def plot_results(results: dict, n_seeds: int, out_png: Path):
    colors = {"Greedy-Chvatal": "#0072B2", "LP-Rounding-1x": "#009E73", "Primal-Dual": "#E69F00", "Exact-BnB": "#D55E00"}
    methods = ["Greedy-Chvatal", "LP-Rounding-1x", "Primal-Dual", "Exact-BnB"]
    rand_regs = ["sparse_random", "medium_random", "dense_random"]
    all_regs = rand_regs + ["chvatal_adversarial"]

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.2), dpi=150)

    # Panel 1: Random regimes zoomed >= 1.0 with [min, max] whiskers
    x1 = np.arange(len(rand_regs))
    w = 0.19
    axes[0].axhline(1.0, color="#111827", ls="--", lw=1.0, zorder=0)
    for idx, m in enumerate(methods):
        means = [results[r]["methods"][m]["approx_ratio_mean"] for r in rand_regs]
        lo = [means[i] - results[rand_regs[i]]["methods"][m]["approx_ratio_min"] for i in range(len(rand_regs))]
        hi = [results[rand_regs[i]]["methods"][m]["approx_ratio_max"] - means[i] for i in range(len(rand_regs))]
        axes[0].bar(x1 + (idx - 1.5) * w, means, width=w, yerr=[lo, hi], capsize=3, color=colors[m], label=m, alpha=0.92, zorder=3)
    axes[0].set_xticks(x1)
    axes[0].set_xticklabels(["Sparse\nRandom", "Medium\nRandom", "Dense\nRandom"], fontsize=9)
    axes[0].set_ylim(0.95, 1.85)
    axes[0].set_ylabel("Approximation Ratio Cost/OPT (whiskers=[min,max])")
    axes[0].set_title(f"Random Instances (n={n_seeds} seeds, zoomed ≥ 1.0)")
    axes[0].grid(axis="y", alpha=0.3)

    # Panel 2: Deterministic Chvatal Adversarial
    x2 = np.arange(len(methods))
    chv = [results["chvatal_adversarial"]["methods"][m]["approx_ratio_mean"] for m in methods]
    bars = axes[1].bar(x2, chv, color=[colors[m] for m in methods], alpha=0.92)
    axes[1].axhline(1.0, color="#111827", ls="--", lw=1.0, zorder=0)
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(["Greedy\nChvátal", "LP-Round\n1x", "Primal\nDual", "Exact\nBnB"], fontsize=9)
    axes[1].set_ylim(0.8, 4.1)
    axes[1].set_ylabel("Approximation Ratio (Cost / OPT)")
    axes[1].set_title("Chvátal Adversarial (k=20, deterministic n=1)")
    axes[1].grid(axis="y", alpha=0.3)
    for b, val in zip(bars, chv):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f}×", ha="center", fontsize=8.5, fontweight="bold")

    # Panel 3: Grouped bar runtime across categorical regimes
    x3 = np.arange(len(all_regs))
    for idx, m in enumerate(methods):
        tms = [results[r]["methods"][m]["runtime_median_ms"] for r in all_regs]
        axes[2].bar(x3 + (idx - 1.5) * w, tms, width=w, color=colors[m], alpha=0.92)
    axes[2].set_yscale("log")
    axes[2].set_xticks(x3)
    axes[2].set_xticklabels(["Sparse", "Medium", "Dense", "Chvátal"], fontsize=9)
    axes[2].set_ylabel("Median Runtime (ms, log scale)")
    axes[2].set_title("Runtime by Regime (Categorical Comparison)")
    axes[2].grid(axis="y", which="both", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=True)
    fig.suptitle("Weighted Set Cover Benchmark V2: Symmetric Pruning & Root LP-Bound Exact BnB", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"version": "V2", "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, len(seeds), root / "assets" / "benchmark.png")
    print("P03 V2 done")


if __name__ == "__main__":
    main()
