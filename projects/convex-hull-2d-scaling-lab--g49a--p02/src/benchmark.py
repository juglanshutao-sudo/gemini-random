"""Benchmark 4 2D Convex Hull algorithms (V2: varied circle angles per seed, log x-axis, 5 repeats)."""
import csv, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter
from hull_algos import andrew_monotone_chain, graham_scan, jarvis_march, quickhull

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gen_points(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    if regime == "uniform_square":
        return [(rng.uniform(0, 1000), rng.uniform(0, 1000)) for _ in range(n)]
    if regime == "circle_perimeter":
        # Distinct random angles on the unit circle per seed
        angles = [rng.uniform(0.0, 2.0 * math.pi) for _ in range(n)]
        return [(500.0 + 400.0 * math.cos(a), 500.0 + 400.0 * math.sin(a)) for a in angles]
    return [(rng.gauss(0, 100), rng.gauss(0, 100)) for _ in range(n)]


def measure(fn, pts, repeats=5):
    h0 = fn(pts)
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(pts)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts), len(h0)


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    regimes = [
        ("uniform_square", "Uniform Square (h = O(log n))"),
        ("circle_perimeter", "Random Circle Perimeter (h = n)"),
        ("gaussian_disk", "Gaussian Cluster (h = O(sqrt(log n)))"),
    ]
    sizes = [100, 300, 700, 1500, 3000]
    algos = [
        ("Andrew Monotone Chain", andrew_monotone_chain, "#1f77b4", "o", "-"),
        ("Graham Scan", graham_scan, "#2ca02c", "D", "--"),
        ("Quickhull (Iter)", quickhull, "#ff7f0e", "^", "-."),
        ("Jarvis March (<=700 on circle)", jarvis_march, "#d62728", "s", ":"),
    ]
    rows = []
    for rkey, _ in regimes:
        for n in sizes:
            instances = [gen_points(n, rkey, 4902 + k * 71 + n) for k in range(5)]
            per_algo = {aname: [] for aname, *_ in algos}
            h_sizes = []
            for inst in instances:
                ref_h = None
                for aname, afn, *_ in algos:
                    if "Jarvis" in aname and rkey == "circle_perimeter" and n > 700:
                        continue
                    t_ms, hlen = measure(afn, inst)
                    if ref_h is None:
                        ref_h = hlen
                        h_sizes.append(hlen)
                    else:
                        assert hlen == ref_h, f"Hull mismatch {aname} {rkey} n={n}: {hlen} vs {ref_h}"
                    per_algo[aname].append(t_ms)
            med_h = int(statistics.median(h_sizes))
            for aname, *_ in algos:
                if not per_algo[aname]:
                    continue
                qs = statistics.quantiles(per_algo[aname], n=4, method="inclusive")
                rows.append({
                    "regime": rkey, "n": n, "hull_size_median": med_h, "algorithm": aname,
                    "p25_ms": round(qs[0], 4), "median_ms": round(qs[1], 4), "p75_ms": round(qs[2], 4),
                })

    with open(os.path.join(ROOT, "data", "benchmark_results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "hull_size_median", "algorithm", "p25_ms", "median_ms", "p75_ms"])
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
        ax.set_xlabel("Input Points n (log scale)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.xaxis.set_major_locator(FixedLocator(sizes))
        ax.xaxis.set_major_formatter(FixedFormatter(["100", "300", "700", "1.5k", "3k"]))
        ax.minorticks_off()
        ax.grid(True, which="major", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), frameon=True)
    fig.suptitle("2D Convex Hull Scaling (V2): 5-Instance Median & True IQR", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(os.path.join(ROOT, "assets", "benchmark.png"), dpi=160)
    print(f"P02 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
