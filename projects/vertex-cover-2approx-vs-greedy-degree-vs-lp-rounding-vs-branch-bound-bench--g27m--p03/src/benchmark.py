import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from vertex_cover import (
    is_valid_cover, vc_2approx_matching, vc_greedy_degree,
    vc_lp_nemhauser_trotter, vc_exact_branch_bound,
    gen_erdos_renyi, gen_barabasi_albert, gen_adversarial_greedy_trap
)

def run_benchmark():
    algos = {
        "2-Approx(Matching)": vc_2approx_matching,
        "Greedy(MaxDegree)": vc_greedy_degree,
        "LP-Rounding(NT)": vc_lp_nemhauser_trotter,
        "Exact(BnB)": vc_exact_branch_bound,
    }
    regimes = {
        "ER(n=36,N=20)": [gen_erdos_renyi(36, 0.18, 100 + s) for s in range(20)],
        "BA(n=40,N=20)": [gen_barabasi_albert(40, 3, 200 + s) for s in range(20)],
        "GreedyTrap(k=12,N=1)": [gen_adversarial_greedy_trap(12)],
    }

    summary = {}
    for r_name, instances in regimes.items():
        summary[r_name] = {}
        opt_sizes = []
        exact_times = []
        for n, edges in instances:
            t0 = time.perf_counter()
            opt = vc_exact_branch_bound(n, edges)
            exact_times.append((time.perf_counter() - t0) * 1000.0)
            assert is_valid_cover(n, edges, opt)
            opt_sizes.append(max(1, len(opt)))
        for a_name, fn in algos.items():
            ratios = []
            times_ms = []
            for idx, (n, edges) in enumerate(instances):
                if a_name == "Exact(BnB)":
                    ratios.append(1.0)
                    times_ms.append(exact_times[idx])
                else:
                    # Batch 5 reps for stable sub-ms timing
                    fn(n, edges)
                    t0 = time.perf_counter()
                    for _ in range(5):
                        cov = fn(n, edges)
                    dt = ((time.perf_counter() - t0) / 5.0) * 1000.0
                    assert is_valid_cover(n, edges, cov)
                    ratios.append(len(cov) / opt_sizes[idx])
                    times_ms.append(dt)
            summary[r_name][a_name] = {
                "n_instances": len(instances),
                "mean_ratio": round(float(np.mean(ratios)), 4),
                "p95_ratio": round(float(np.percentile(ratios, 95)), 4),
                "median_ms": round(float(np.median(times_ms)), 4),
                "iqr_ms": round(float(np.percentile(times_ms, 75) - np.percentile(times_ms, 25)), 4),
            }

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w") as f:
        json.dump(summary, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), dpi=160)
    r_names = list(regimes.keys())
    a_names = list(algos.keys())
    colors = ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4"]
    markers = ["o", "s", "^", "D"]
    x = np.arange(len(r_names))
    w = 0.19
    for idx, a_name in enumerate(a_names):
        means = [summary[r][a_name]["mean_ratio"] for r in r_names]
        p95s = [summary[r][a_name]["p95_ratio"] for r in r_names]
        ax1.bar(x + (idx - 1.5) * w, means, width=w, color=colors[idx], label=a_name)
        ax1.scatter(x + (idx - 1.5) * w, p95s, marker="^", color="black", s=22, zorder=5)
    ax1.axhline(1.0, color="gray", linestyle="--", linewidth=1.0)
    ax1.set_xticks(x); ax1.set_xticklabels(r_names)
    ax1.set_ylabel("Approximation Ratio (|C| / |OPT|, ▲=p95)")
    ax1.set_title("A. Vertex Cover Quality (No Asymmetric Post-Processing)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="upper left", framealpha=0.92)

    # Panel B: log-scale dot+IQR markers (not bars on log axis!)
    for idx, a_name in enumerate(a_names):
        ms = [max(summary[r][a_name]["median_ms"], 1e-4) for r in r_names]
        iqr = [summary[r][a_name]["iqr_ms"] / 2.0 for r in r_names]
        ax2.errorbar(x + (idx - 1.5) * 0.12, ms, yerr=iqr, fmt=markers[idx], color=colors[idx], markersize=7, capsize=3, linewidth=1.5, label=a_name)
    ax2.set_yscale("log")
    ax2.set_xticks(x); ax2.set_xticklabels(r_names)
    ax2.set_ylabel("Median Runtime (ms, log scale, ±IQR/2)")
    ax2.set_title("B. Solver Runtime (Point + Spread on Log Scale)", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y", which="both", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 V2 benchmark complete:", json.dumps(summary))

if __name__ == "__main__":
    run_benchmark()
