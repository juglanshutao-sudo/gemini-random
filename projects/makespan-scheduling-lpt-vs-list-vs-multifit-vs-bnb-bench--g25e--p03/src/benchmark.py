import heapq, json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def schedule_list(jobs: list, m: int):
    loads = [(0.0, i) for i in range(m)]
    heapq.heapify(loads)
    for j in jobs:
        ld, idx = heapq.heappop(loads)
        heapq.heappush(loads, (ld + j, idx))
    return max(ld for ld, _ in loads)


def schedule_lpt(jobs: list, m: int):
    return schedule_list(sorted(jobs, reverse=True), m)


def _ffd_bins(sorted_jobs: list, cap: float) -> int:
    bins = []
    for j in sorted_jobs:
        if j > cap + 1e-12:
            return 10**9
        placed = False
        for i in range(len(bins)):
            if bins[i] + j <= cap + 1e-12:
                bins[i] += j
                placed = True
                break
        if not placed:
            bins.append(j)
    return len(bins)


def schedule_multifit(jobs: list, m: int, k_iter: int = 12) -> float:
    # Coffman-Garey-Johnson (1978) MULTIFIT: binary search on FFD bin capacity
    sjobs = sorted(jobs, reverse=True)
    lo = max(max(sjobs), sum(sjobs) / m)
    hi = max(max(sjobs), 2.0 * sum(sjobs) / m)
    best = schedule_lpt(sjobs, m)
    hi = min(hi, best)
    for _ in range(k_iter):
        mid = 0.5 * (lo + hi)
        if _ffd_bins(sjobs, mid) <= m:
            best = min(best, mid)
            hi = mid
        else:
            lo = mid
    # Compute exact achieved makespan of FFD at best cap
    bins = []
    for j in sjobs:
        for i in range(len(bins)):
            if bins[i] + j <= best + 1e-9:
                bins[i] += j
                break
        else:
            bins.append(j)
    return max(bins) if len(bins) <= m else schedule_lpt(sjobs, m)


def schedule_exact_bnb(jobs: list, m: int, max_nodes: int = 200000) -> float:
    sjobs = sorted(jobs, reverse=True)
    n = len(sjobs)
    lb_global = max(sjobs[0], sum(sjobs) / m)
    best = min(schedule_lpt(sjobs, m), schedule_multifit(sjobs, m))
    if best <= lb_global + 1e-9:
        return best
    loads = [0.0] * m
    nodes = 0

    def dfs(idx: int):
        nonlocal best, nodes
        nodes += 1
        if nodes > max_nodes:
            return
        if idx == n:
            mk = max(loads)
            if mk < best:
                best = mk
            return
        j = sjobs[idx]
        seen = set()
        for i in range(m):
            ld = loads[i]
            if ld in seen:
                continue  # Symmetry breaking across identical-load machines
            seen.add(ld)
            if ld + j >= best - 1e-9:
                continue
            loads[i] += j
            dfs(idx + 1)
            loads[i] -= j
            if best <= lb_global + 1e-9:
                return

    dfs(0)
    return best


def generate_graham_worst_lpt(m: int = 4):
    # Graham (1969) tight worst-case for LPT: ratio = 4/3 - 1/(3m)
    jobs = []
    for i in range(m):
        jobs.extend([2 * m - 1 - i, 2 * m - 1 - i])
    jobs.append(m)
    return [float(x) for x in jobs]


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139, 151, 163)):
    m = 4
    regimes = [
        {"name": "uniform_14", "type": "uniform", "n": 14},
        {"name": "heavy_tail_14", "type": "lognormal", "n": 14},
        {"name": "bimodal_14", "type": "bimodal", "n": 14},
        {"name": "graham_lpt_adversarial", "type": "graham", "n": 9},
    ]
    methods = ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]
    results = {}

    for reg in regimes:
        use_seeds = seeds if reg["type"] != "graham" else (11,)
        stats = {k: {"ratio": [], "ms": []} for k in methods}
        for seed in use_seeds:
            rng = np.random.default_rng(seed)
            if reg["type"] == "uniform":
                jobs = rng.integers(5, 50, size=reg["n"]).astype(float).tolist()
            elif reg["type"] == "lognormal":
                jobs = np.round(rng.lognormal(2.2, 0.85, size=reg["n"]), 2).tolist()
            elif reg["type"] == "bimodal":
                a = rng.uniform(5, 12, size=reg["n"] // 2)
                b = rng.uniform(35, 55, size=reg["n"] - reg["n"] // 2)
                jobs = np.concatenate([a, b]).tolist()
                rng.shuffle(jobs)
            else:
                jobs = generate_graham_worst_lpt(m)

            t0 = time.perf_counter()
            opt = schedule_exact_bnb(jobs, m)
            opt_ms = (time.perf_counter() - t0) * 1000.0
            stats["Exact-BnB"]["ratio"].append(1.0)
            stats["Exact-BnB"]["ms"].append(opt_ms)

            for k, fn in [
                ("List-Sched", lambda: schedule_list(jobs, m)),
                ("LPT", lambda: schedule_lpt(jobs, m)),
                ("MULTIFIT", lambda: schedule_multifit(jobs, m)),
            ]:
                t0 = time.perf_counter()
                mk = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                stats[k]["ratio"].append(mk / opt)
                stats[k]["ms"].append(dt_ms)

        results[reg["name"]] = {
            k: {
                "ratio_mean": round(float(np.mean(v["ratio"])), 4),
                "ratio_min": round(float(np.min(v["ratio"])), 4),
                "ratio_max": round(float(np.max(v["ratio"])), 4),
                "runtime_median_ms": round(float(np.median(v["ms"])), 4),
            }
            for k, v in stats.items()
        }
    return results, list(seeds)


def plot_results(results: dict, n_seeds: int, out_png: Path):
    colors = {"List-Sched": "#D55E00", "LPT": "#0072B2", "MULTIFIT": "#009E73", "Exact-BnB": "#CC79A7"}
    methods = ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]
    regs = list(results.keys())
    labels = ["Uniform\n(n=14, m=4)", "Heavy-Tail\n(n=14, m=4)", "Bimodal\n(n=14, m=4)", "Graham LPT\nAdversarial"]

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=150)
    x = np.arange(len(regs))
    w = 0.19
    axes[0].axhline(1.0, color="#111827", ls="--", lw=1.0, zorder=0)
    for idx, m in enumerate(methods):
        means = [results[r][m]["ratio_mean"] for r in regs]
        lo = [means[i] - results[regs[i]][m]["ratio_min"] for i in range(len(regs))]
        hi = [results[regs[i]][m]["ratio_max"] - means[i] for i in range(len(regs))]
        axes[0].bar(x + (idx - 1.5) * w, means, width=w, yerr=[lo, hi], capsize=2.5, color=colors[m], label=m, alpha=0.92, zorder=3)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=9)
    axes[0].set_ylim(0.96, 1.45)
    axes[0].set_ylabel("Makespan Ratio C_max / OPT (whiskers=[min,max])")
    axes[0].set_title(f"Makespan Approximation Ratio (n={n_seeds} seeds)")
    axes[0].grid(axis="y", alpha=0.3)

    for idx, m in enumerate(methods):
        tms = [results[r][m]["runtime_median_ms"] for r in regs]
        axes[1].bar(x + (idx - 1.5) * w, tms, width=w, color=colors[m], alpha=0.92)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, fontsize=9)
    axes[1].set_ylabel("Median Runtime (ms, log scale)")
    axes[1].set_title("Runtime Comparison Across Scheduling Regimes")
    axes[1].grid(axis="y", which="both", alpha=0.3)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=True)
    fig.suptitle("Parallel Machine Makespan Scheduling (P||C_max): List vs LPT vs MULTIFIT vs Exact BnB", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"m": 4, "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, len(seeds), root / "assets" / "benchmark.png")
    print("P03 done")


if __name__ == "__main__":
    main()
