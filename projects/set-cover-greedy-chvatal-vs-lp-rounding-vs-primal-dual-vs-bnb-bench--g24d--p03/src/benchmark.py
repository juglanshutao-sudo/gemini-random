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


def generate_chvatal_adversarial(k: int = 16):
    # Classic tight H_n example: elements 0..k-1 with singleton sets of cost 1/(i+1) and 1 full set of cost 1 + eps
    sets = [{i} for i in range(k)] + [set(range(k))]
    costs = [1.0 / (k - i) for i in range(k)] + [1.005]
    return k, sets, costs


def solve_greedy_chvatal(n_elem: int, sets: list, costs: list):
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
        chosen.append(best_idx)
        uncovered -= sets[best_idx]
    return chosen, sum(costs[i] for i in chosen)


def solve_primal_dual(n_elem: int, sets: list, costs: list):
    # Hochbaum 1982 Primal-Dual f-approximation
    m = len(sets)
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
        tight = []
        for i in cand:
            rem_cost[i] -= delta
            if rem_cost[i] <= 1e-12:
                tight.append(i)
        for i in tight:
            if i not in chosen:
                chosen.append(i)
                uncovered -= sets[i]
    # Reverse-delete redundancy pruning
    final = list(chosen)
    for i in reversed(chosen):
        test_cov = set()
        for j in final:
            if j != i:
                test_cov |= sets[j]
        if len(test_cov) == n_elem:
            final.remove(i)
    return final, sum(costs[i] for i in final)


def solve_lp_rounding(n_elem: int, sets: list, costs: list, seed: int = 0):
    m = len(sets)
    A = np.zeros((n_elem, m), dtype=np.float64)
    for j, s in enumerate(sets):
        for e in s:
            A[e, j] = -1.0
    b = -np.ones(n_elem, dtype=np.float64)
    res = linprog(c=np.array(costs), A_ub=A, b_ub=b, bounds=(0.0, 1.0), method="highs")
    x = np.clip(res.x, 0.0, 1.0)
    rng = np.random.default_rng(seed)
    rounds = max(1, int(math.ceil(math.log(max(n_elem, 2)))))
    best_chosen = None
    best_cost = float("inf")
    for _ in range(12):
        chosen_set = set()
        for _r in range(rounds):
            picks = np.where(rng.random(m) < x)[0].tolist()
            chosen_set.update(picks)
        uncovered = set(range(n_elem))
        for j in chosen_set:
            uncovered -= sets[j]
        # Repair any uncovered elements greedily
        while uncovered:
            best_j = min(
                (j for j in range(m) if len(sets[j] & uncovered) > 0),
                key=lambda j: costs[j] / len(sets[j] & uncovered),
            )
            chosen_set.add(best_j)
            uncovered -= sets[best_j]
        # Prune redundant sets in descending cost order
        ordered = sorted(chosen_set, key=lambda j: costs[j], reverse=True)
        for j in ordered:
            other = chosen_set - {j}
            if len(set().union(*(sets[k] for k in other))) == n_elem:
                chosen_set = other
        c = sum(costs[j] for j in chosen_set)
        if c < best_cost:
            best_cost = c
            best_chosen = sorted(chosen_set)
    return best_chosen, best_cost


def solve_exact_bnb(n_elem: int, sets: list, costs: list):
    # Branch-and-bound with bitmasks and greedy upper bound + LP lower bound at root
    full_mask = (1 << n_elem) - 1
    masks = []
    for s in sets:
        mk = 0
        for e in s:
            mk |= (1 << e)
        masks.append(mk)
    order = sorted(range(len(sets)), key=lambda i: costs[i] / max(1, len(sets[i])))
    best_sol, best_cost = solve_greedy_chvatal(n_elem, sets, costs)

    elem_sets = [[] for _ in range(n_elem)]
    for i in order:
        for e in sets[i]:
            elem_sets[e].append(i)

    def dfs(cov_mask: int, cur_cost: float, cur_sol: list):
        nonlocal best_cost, best_sol
        if cur_cost >= best_cost - 1e-9:
            return
        if cov_mask == full_mask:
            best_cost = cur_cost
            best_sol = list(cur_sol)
            return
        # Pick uncovered element with minimum frequency (MRV heuristic)
        uncov_mask = full_mask ^ cov_mask
        best_e = -1
        best_len = 10**9
        for e in range(n_elem):
            if (uncov_mask >> e) & 1:
                ln = len(elem_sets[e])
                if ln < best_len:
                    best_len = ln
                    best_e = e
        # Lower bound: min cost to cover best_e
        min_step = min(costs[i] for i in elem_sets[best_e])
        if cur_cost + min_step >= best_cost - 1e-9:
            return
        for i in elem_sets[best_e]:
            cur_sol.append(i)
            dfs(cov_mask | masks[i], cur_cost + costs[i], cur_sol)
            cur_sol.pop()

    dfs(0, 0.0, [])
    return best_sol, best_cost


def verify_cover(n_elem: int, sets: list, chosen: list) -> bool:
    cov = set()
    for i in chosen:
        cov |= sets[i]
    return len(cov) == n_elem


def run_benchmark(seeds=(11, 23, 37, 53, 71)):
    regimes = [
        {"name": "sparse_random", "type": "random", "n_elem": 26, "n_sets": 34, "density": 0.18},
        {"name": "medium_random", "type": "random", "n_elem": 28, "n_sets": 36, "density": 0.28},
        {"name": "dense_random", "type": "random", "n_elem": 28, "n_sets": 36, "density": 0.42},
        {"name": "chvatal_adversarial", "type": "chvatal", "n_elem": 20},
    ]
    methods = ["Greedy-Chvatal", "LP-Rounding", "Primal-Dual", "Exact-BnB"]
    results = {}

    for reg in regimes:
        stats = {m: {"ratio": [], "ms": []} for m in methods}
        use_seeds = seeds if reg["type"] == "random" else (11,)
        for seed in use_seeds:
            rng = np.random.default_rng(seed)
            if reg["type"] == "random":
                n_elem, sets, costs = generate_random_instance(reg["n_elem"], reg["n_sets"], reg["density"], rng)
            else:
                n_elem, sets, costs = generate_chvatal_adversarial(reg["n_elem"])

            t0 = time.perf_counter()
            opt_sol, opt_cost = solve_exact_bnb(n_elem, sets, costs)
            opt_ms = (time.perf_counter() - t0) * 1000.0
            assert verify_cover(n_elem, sets, opt_sol)
            stats["Exact-BnB"]["ratio"].append(1.0)
            stats["Exact-BnB"]["ms"].append(opt_ms)

            for m, fn in [
                ("Greedy-Chvatal", lambda: solve_greedy_chvatal(n_elem, sets, costs)),
                ("LP-Rounding", lambda: solve_lp_rounding(n_elem, sets, costs, seed=seed)),
                ("Primal-Dual", lambda: solve_primal_dual(n_elem, sets, costs)),
            ]:
                t0 = time.perf_counter()
                sol, cost = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert verify_cover(n_elem, sets, sol)
                stats[m]["ratio"].append(cost / opt_cost)
                stats[m]["ms"].append(dt_ms)

        results[reg["name"]] = {
            m: {
                "approx_ratio_mean": round(float(np.mean(v["ratio"])), 4),
                "approx_ratio_std": round(float(np.std(v["ratio"])), 4),
                "runtime_ms": round(float(np.mean(v["ms"])), 3),
            }
            for m, v in stats.items()
        }
    return results


def plot_results(results: dict, out_png: Path):
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=150)
    methods = ["Greedy-Chvatal", "LP-Rounding", "Primal-Dual", "Exact-BnB"]
    colors = {"Greedy-Chvatal": "#2563eb", "LP-Rounding": "#059669", "Primal-Dual": "#d97706", "Exact-BnB": "#dc2626"}
    reg_names = list(results.keys())
    x = np.arange(len(reg_names))
    w = 0.19

    for idx, m in enumerate(methods):
        means = [results[r][m]["approx_ratio_mean"] for r in reg_names]
        stds = [results[r][m]["approx_ratio_std"] for r in reg_names]
        axes[0].bar(x + (idx - 1.5) * w, means, width=w, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.9)
    axes[0].axhline(1.0, color="#111827", ls="--", lw=1.0)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Sparse\nRandom", "Medium\nRandom", "Dense\nRandom", "Chvatal\nAdversarial"], fontsize=9)
    axes[0].set_ylabel("Approximation Ratio (Cost / OPT)")
    axes[0].set_title("Weighted Set Cover Approximation Ratio (lower is better)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8)

    for idx, m in enumerate(methods):
        avg_ms = [results[r][m]["runtime_ms"] for r in reg_names]
        axes[1].plot(x, avg_ms, marker="o", lw=2.0, label=m, color=colors[m])
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Sparse", "Medium", "Dense", "Chvatal"])
    axes[1].set_ylabel("Runtime (ms, log scale)")
    axes[1].set_title("Solver Runtime Scaling Across Regimes")
    axes[1].grid(True, which="both", alpha=0.3)
    axes[1].legend(fontsize=8)

    fig.suptitle("Weighted Set Cover Benchmark: Greedy vs LP Rounding vs Primal-Dual vs Exact BnB", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"seeds": [11, 23, 37, 53, 71], "regimes": results}, f, indent=2)
    plot_results(results, root / "assets" / "benchmark.png")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
