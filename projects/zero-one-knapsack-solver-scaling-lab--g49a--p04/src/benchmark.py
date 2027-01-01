"""Benchmark 4 exact 0/1 Knapsack solvers (V2: explicit <=20 legend/callout, 5 repeats, all-instance checks)."""
import csv, json, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from knapsack_algos import dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gen_instance(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    if regime == "small_w":
        return [(rng.randint(5, 45), rng.randint(10, 100)) for _ in range(n)], 200
    if regime == "large_w":
        return [(rng.randint(1000, 15000), rng.randint(100, 10000)) for _ in range(n)], 50000
    items = []
    for _ in range(n):
        w = rng.randint(10, 60)
        items.append((w, w + 10))
    return items, sum(w for w, _ in items) // 2


def measure(fn, items, cap, repeats=5):
    ans = fn(items, cap)
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(items, cap)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts), ans


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    regimes = [
        ("small_w", "Small Capacity (W = 200)"),
        ("large_w", "Large Capacity (W = 50,000)"),
        ("strongly_corr", "Strongly Correlated (v = w + 10)"),
    ]
    sizes = [12, 16, 20, 24, 28]
    algos = [
        ("1D Bottom-Up DP", dp_1d_knapsack, "#1f77b4", "o", "-"),
        ("Top-Down Memo DP (Iter)", memo_dp_knapsack, "#2ca02c", "D", "--"),
        ("Branch & Bound (<=20 on corr)", branch_and_bound_knapsack, "#d62728", "s", "-."),
        ("Meet-in-the-Middle", meet_in_middle_knapsack, "#ff7f0e", "^", ":"),
    ]
    rows = []
    for rkey, _ in regimes:
        for n in sizes:
            instances = [gen_instance(n, rkey, 4904 + k * 89 + n) for k in range(5)]
            per_algo = {aname: [] for aname, *_ in algos}
            for items, cap in instances:
                ref = None
                for aname, afn, *_ in algos:
                    if rkey == "strongly_corr" and "Branch" in aname and n > 20:
                        continue
                    t_ms, ans = measure(afn, items, cap)
                    if ref is None:
                        ref = ans
                    else:
                        assert ans == ref, f"Mismatch {aname} {rkey} n={n}: {ans} vs {ref}"
                    per_algo[aname].append(t_ms)
            for aname, *_ in algos:
                if not per_algo[aname]:
                    continue
                qs = statistics.quantiles(per_algo[aname], n=4, method="inclusive")
                rows.append({
                    "regime": rkey, "n": n, "algorithm": aname,
                    "p25_ms": round(qs[0], 4), "median_ms": round(qs[1], 4), "p75_ms": round(qs[2], 4),
                })

    with open(os.path.join(ROOT, "data", "benchmark_results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "data", "benchmark_summary.json"), "w") as f:
        json.dump(rows, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, (rkey, rtitle) in zip(axes, regimes):
        for aname, _, color, marker, ls in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == aname]
            if not sub:
                continue
            xs = [r["n"] for r in sub]
            ys = [r["median_ms"] for r in sub]
            yerr_lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in sub]
            yerr_hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in sub]
            ax.errorbar(xs, ys, yerr=[yerr_lo, yerr_hi], label=aname, color=color,
                        marker=marker, linestyle=ls, linewidth=2, capsize=3, alpha=0.9)
        ax.set_title(rtitle, fontweight="bold")
        ax.set_xlabel("Items n")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.grid(True, which="both", linestyle="--", alpha=0.3)
    axes[2].text(0.97, 0.05, "B&B capped at n<=20\n(exponential on v=w+10)",
                 transform=axes[2].transAxes, ha="right", va="bottom", fontsize=8.5,
                 style="italic", color="#991b1b", bbox=dict(boxstyle="round,pad=0.3", fc="#fef2f2", ec="#fca5a5"))
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), frameon=True)
    fig.suptitle("Exact 0/1 Knapsack Scaling (V2): 5-Instance Median & True IQR", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(os.path.join(ROOT, "assets", "benchmark.png"), dpi=160)
    print(f"P04 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
