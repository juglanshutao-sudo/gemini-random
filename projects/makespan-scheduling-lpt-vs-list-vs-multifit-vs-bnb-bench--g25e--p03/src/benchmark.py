"""Parallel Machine Makespan Scheduling Benchmark (V2): List vs LPT vs MULTIFIT vs Exact BnB."""
import heapq
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def schedule_list(jobs: list[float], m: int) -> float:
    if m <= 0:
        raise ValueError("m must be >= 1")
    if not jobs:
        return 0.0
    loads = [0.0] * m
    heapq.heapify(loads)
    for j in jobs:
        smallest = heapq.heappop(loads)
        heapq.heappush(loads, smallest + j)
    return max(loads)


def schedule_lpt(jobs: list[float], m: int) -> float:
    return schedule_list(sorted(jobs, reverse=True), m)


def _ffd_bins(sorted_jobs: list[float], cap: float) -> int:
    bins: list[float] = []
    for j in sorted_jobs:
        placed = False
        for i in range(len(bins)):
            if bins[i] + j <= cap + 1e-11:
                bins[i] += j
                placed = True
                break
        if not placed:
            bins.append(j)
    return len(bins)


def schedule_multifit(jobs: list[float], m: int, k_iter: int = 12) -> float:
    if not jobs:
        return 0.0
    sjobs = sorted(jobs, reverse=True)
    lo = max(sjobs[0], sum(sjobs) / m)
    lpt_mk = schedule_list(sjobs, m)
    hi = min(max(sjobs[0], 2.0 * sum(sjobs) / m), lpt_mk)
    best = hi
    for _ in range(k_iter):
        mid = 0.5 * (lo + hi)
        if _ffd_bins(sjobs, mid) <= m:
            best = mid
            hi = mid
        else:
            lo = mid
    bins: list[float] = []
    for j in sjobs:
        for i in range(len(bins)):
            if bins[i] + j <= best + 1e-11:
                bins[i] += j
                break
        else:
            bins.append(j)
    return max(bins) if len(bins) <= m else lpt_mk


def schedule_exact_bnb(jobs: list[float], m: int, max_nodes: int = 500000) -> tuple[float, int, bool]:
    """V2 Fix (R1/R2 P0): Returns (makespan, nodes, proven_optimal) with suffix-sum LB & zero float drift."""
    if not jobs:
        return 0.0, 0, True
    sjobs = sorted(jobs, reverse=True)
    n = len(sjobs)
    lb_global = max(sjobs[0], sum(sjobs) / m)
    best = min(schedule_lpt(sjobs, m), schedule_multifit(sjobs, m))
    if best <= lb_global + 1e-9:
        return best, 1, True

    suffix_sum = [0.0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix_sum[i] = suffix_sum[i + 1] + sjobs[i]

    loads = [0.0] * m
    nodes = 0
    timed_out = False

    def dfs(idx: int, cur_max: float):
        nonlocal best, nodes, timed_out
        if timed_out:
            return
        nodes += 1
        if nodes > max_nodes:
            timed_out = True
            return
        if idx == n:
            if cur_max < best:
                best = cur_max
            return
        # Lower-bound pruning via remaining total work
        if (sum(loads) + suffix_sum[idx]) / m >= best - 1e-9:
            return
        j = sjobs[idx]
        seen = set()
        for i in range(m):
            old_ld = loads[i]
            key = round(old_ld, 9)
            if key in seen:
                continue
            seen.add(key)
            nxt = old_ld + j
            if nxt >= best - 1e-9:
                continue
            loads[i] = nxt
            dfs(idx + 1, nxt if nxt > cur_max else cur_max)
            loads[i] = old_ld  # Exact restore (zero floating-point drift)
            if best <= lb_global + 1e-9:
                return

    dfs(0, 0.0)
    return best, nodes, (not timed_out)


def generate_graham_worst_lpt(m: int = 4) -> list[float]:
    jobs = []
    for k in range(m, 2 * m):
        jobs.extend([float(k), float(k)])
    jobs.append(float(m))
    return sorted(jobs, reverse=True)


def time_repeated(fn, repeats: int) -> tuple[object, float]:
    out = fn()
    t0 = time.perf_counter_ns()
    for _ in range(repeats):
        out = fn()
    return out, (time.perf_counter_ns() - t0) / (repeats * 1e6)


def run_benchmark():
    m = 4
    n_seeds = 12
    regimes = {}

    for rname in ["uniform_14", "heavy_tail_14", "bimodal_14", "graham_lpt_adversarial"]:
        ratios = {a: [] for a in ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]}
        times = {a: [] for a in ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]}
        bnb_nodes = []
        proven_count = 0
        iters = 1 if rname == "graham_lpt_adversarial" else n_seeds

        for s in range(iters):
            rng = np.random.default_rng(300 + s)
            if rname == "uniform_14":
                jobs = rng.uniform(1.0, 20.0, size=14).tolist()
            elif rname == "heavy_tail_14":
                jobs = rng.lognormal(mean=1.5, sigma=0.9, size=14).tolist()
            elif rname == "bimodal_14":
                jobs = np.concatenate([rng.uniform(1.0, 3.0, size=8), rng.uniform(12.0, 18.0, size=6)]).tolist()
                rng.shuffle(jobs)
            else:
                jobs = generate_graham_worst_lpt(m)

            (opt, nodes, proven), dt_bnb = time_repeated(lambda: schedule_exact_bnb(jobs, m), repeats=1)
            if proven:
                proven_count += 1
            bnb_nodes.append(nodes)
            times["Exact-BnB"].append(dt_bnb)
            ratios["Exact-BnB"].append(1.0)

            for aname, fn in [
                ("List-Sched", lambda: schedule_list(jobs, m)),
                ("LPT", lambda: schedule_lpt(jobs, m)),
                ("MULTIFIT", lambda: schedule_multifit(jobs, m)),
            ]:
                mk, dt_ms = time_repeated(fn, repeats=150)
                times[aname].append(dt_ms)
                ratios[aname].append(mk / opt)

        regimes[rname] = {
            "n_instances": iters,
            "n_jobs": 9 if rname == "graham_lpt_adversarial" else 14,
            "bnb_proven_optimal_rate": round(proven_count / iters, 4),
            "bnb_median_nodes": int(np.median(bnb_nodes)),
            "algos": {},
        }
        for aname in ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]:
            r_arr = np.array(ratios[aname])
            t_arr = np.array(times[aname])
            regimes[rname]["algos"][aname] = {
                "ratio_mean": round(float(np.mean(r_arr)), 4),
                "ratio_median": round(float(np.median(r_arr)), 4),
                "ratio_iqr": round(float(np.percentile(r_arr, 75) - np.percentile(r_arr, 25)), 4),
                "ratio_min": round(float(np.min(r_arr)), 4),
                "ratio_max": round(float(np.max(r_arr)), 4),
                "runtime_median_ms": round(float(np.median(t_arr)), 5),
                "runtime_iqr_ms": round(float(np.percentile(t_arr, 75) - np.percentile(t_arr, 25)), 5),
            }
    return {"m": m, "seeds": n_seeds, "regimes": regimes}


def plot_results(metrics: dict, out_png: Path):
    algos = ["List-Sched", "LPT", "MULTIFIT", "Exact-BnB"]
    colors = {"List-Sched": "#D55E00", "LPT": "#0072B2", "MULTIFIT": "#009E73", "Exact-BnB": "#CC79A7"}
    rnames = list(metrics["regimes"].keys())
    labels = ["Uniform\n(14 jobs, m=4)", "Heavy-Tail\n(14 jobs, m=4)", "Bimodal\n(14 jobs, m=4)", "Graham LPT\nAdversarial (9 jobs)"]
    x = np.arange(len(rnames))
    w = 0.2

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.4), dpi=150)
    max_y = 1.0
    for idx, a in enumerate(algos):
        means = [metrics["regimes"][r]["algos"][a]["ratio_mean"] for r in rnames]
        lo_err = [means[i] - metrics["regimes"][r]["algos"][a]["ratio_min"] for i, r in enumerate(rnames)]
        hi_err = [metrics["regimes"][r]["algos"][a]["ratio_max"] - means[i] for i, r in enumerate(rnames)]
        max_y = max(max_y, max(metrics["regimes"][r]["algos"][a]["ratio_max"] for r in rnames))
        ax1.bar(x + (idx - 1.5) * w, means, width=w, color=colors[a], label=a, yerr=[lo_err, hi_err], capsize=3)
        rts = [max(metrics["regimes"][r]["algos"][a]["runtime_median_ms"], 1e-4) for r in rnames]
        ax2.bar(x + (idx - 1.5) * w, rts, width=w, color=colors[a], label=a)

    ax1.axhline(1.0, color="#333333", ls="--", lw=1.0)
    # V2 Fix (R3 P0): Dynamic headroom prevents clipping Heavy-Tail max whisker
    ax1.set_ylim(0.95, max_y + 0.06)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel(r"Makespan Ratio $C_{\max} / \mathrm{OPT}$ (whiskers = [min, max])")
    ax1.set_title("Makespan Approximation Ratio (12 stochastic seeds; 1 exact adversarial)")
    ax1.grid(True, axis="y", alpha=0.3)

    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("Median Runtime (ms, log scale, 150-repeat heuristics)")
    ax2.set_title("Runtime Comparison Across Scheduling Regimes")
    ax2.grid(True, axis="y", which="both", alpha=0.3)

    handles, leg_labels = ax1.get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True)
    fig.suptitle(r"Parallel Machine Makespan Scheduling ($P \parallel C_{\max}$): List vs LPT vs MULTIFIT vs Exact BnB", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    metrics = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    plot_results(metrics, root / "assets" / "benchmark.png")
    print("P03 V2 done")


if __name__ == "__main__":
    main()
