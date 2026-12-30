"""P03 V2 Benchmark: Next-Fit vs Harmonic-10 vs First-Fit vs FFD vs BFD vs Exact ILP (HiGHS)."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from binpack_algos import (
    generate_items, lower_bound_l1, lower_bound_l2,
    pack_next_fit, pack_harmonic_k, pack_first_fit, pack_ffd, pack_bfd, pack_ilp_exact,
)

os.makedirs("results", exist_ok=True)
algos_fast = [
    ("Next-Fit", pack_next_fit),
    ("Harmonic-10", lambda it: pack_harmonic_k(it, 10)),
    ("First-Fit", pack_first_fit),
    ("FFD", pack_ffd),
    ("BFD", pack_bfd),
]

# Panel A: Exact Optimality Ratio (Bins / OPT) on N=24 across 3 distributions including Hard Triplets!
dists = [("Uniform", "uniform"), ("Bimodal", "bimodal"), ("Hard Triplets", "hard_triplets")]
metrics = {"exact_opt_ratio_n24": {}, "l2_ratio_n200": {}, "runtime_ms": {}, "ilp_n24_ms": {}}
seeds_ilp = list(range(12))
for dlabel, dkey in dists:
    metrics["exact_opt_ratio_n24"][dlabel] = {}
    ilp_times = []
    opts = []
    instances = []
    for s in seeds_ilp:
        it = generate_items(dkey, 24, seed=400 + s)
        t0 = time.perf_counter()
        opt = pack_ilp_exact(it, time_limit=1.5)["bins"]
        ilp_times.append((time.perf_counter() - t0) * 1000.0)
        opts.append(opt)
        instances.append(it)
    metrics["ilp_n24_ms"][dlabel] = float(np.median(ilp_times))
    for aname, fn in algos_fast:
        ratios = [fn(it) / opt for it, opt in zip(instances, opts)]
        metrics["exact_opt_ratio_n24"][dlabel][aname] = {
            "med": float(np.median(ratios)), "p25": float(np.percentile(ratios, 25)), "p75": float(np.percentile(ratios, 75))
        }
    metrics["exact_opt_ratio_n24"][dlabel]["Exact ILP"] = {"med": 1.0, "p25": 1.0, "p75": 1.0}

# Also compute N=200 L2-normalized ratios for Pareto
for dlabel, dkey in dists:
    metrics["l2_ratio_n200"][dlabel] = {}
    for aname, fn in algos_fast:
        ratios = []
        for s in range(15):
            it = generate_items(dkey, 200, seed=500 + s)
            ratios.append(fn(it) / lower_bound_l2(it))
        metrics["l2_ratio_n200"][dlabel][aname] = {
            "med": float(np.median(ratios)), "p25": float(np.percentile(ratios, 25)), "p75": float(np.percentile(ratios, 75))
        }

# Panel B: Log-log runtime scaling with batch-repeated microbenchmarking
ns = [100, 300, 600, 1000]
for aname, fn in algos_fast:
    metrics["runtime_ms"][aname] = {}
    for n in ns:
        ts = []
        reps = 40 if aname in ("Next-Fit", "Harmonic-10") else 5
        for s in range(12):
            it = generate_items("uniform", n, seed=600 + s)
            t0 = time.perf_counter()
            for _ in range(reps):
                fn(it)
            ts.append((time.perf_counter() - t0) * 1000.0 / reps)
        metrics["runtime_ms"][aname][str(n)] = {
            "med": float(np.median(ts)), "p25": float(np.percentile(ts, 25)), "p75": float(np.percentile(ts, 75))
        }

with open("results/binpack_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

colors = {"Next-Fit": "#64748b", "Harmonic-10": "#f59e0b", "First-Fit": "#ea580c", "FFD": "#1d63dc", "BFD": "#16a34a", "Exact ILP": "#9333ea"}
fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
fig.suptitle("1D Bin Packing V2: Next-Fit vs Harmonic-10 vs First-Fit vs FFD vs BFD vs Exact ILP (g23c P03)", fontsize=12.5, fontweight="bold")

# Panel A: Exact OPT Ratio on N=24
ax = axes[0]
x = np.arange(len(dists))
all_names = [a for a, _ in algos_fast] + ["Exact ILP"]
offsets = np.linspace(-0.30, 0.30, len(all_names))
ax.axhline(11.0 / 9.0, color="#dc2626", ls="--", lw=1.1, label="FFD Asymptotic Bound (11/9 vs OPT)")
for aname, off in zip(all_names, offsets):
    meds = [metrics["exact_opt_ratio_n24"][d[0]][aname]["med"] for d in dists]
    lo = [max(0.0, metrics["exact_opt_ratio_n24"][d[0]][aname]["med"] - metrics["exact_opt_ratio_n24"][d[0]][aname]["p25"]) for d in dists]
    hi = [max(0.0, metrics["exact_opt_ratio_n24"][d[0]][aname]["p75"] - metrics["exact_opt_ratio_n24"][d[0]][aname]["med"]) for d in dists]
    ax.errorbar(x + off, meds, yerr=[lo, hi], fmt="o", color=colors[aname], capsize=3, markersize=5.5, label=aname)
ax.set_xticks(x); ax.set_xticklabels([d[0] for d in dists], fontsize=9)
ax.set_ylabel("Bins / Exact ILP Optimum (N=24, 12 seeds)")
ax.set_title("A. True Optimality Gap vs Exact ILP", fontweight="bold")
ax.grid(True, alpha=0.25)

# Panel B: Log-Log Runtime Scaling with empirical slope
ax = axes[1]
log_n = np.log(np.array(ns, dtype=float))
for aname, _ in algos_fast:
    meds = np.array([metrics["runtime_ms"][aname][str(n)]["med"] for n in ns])
    p25 = np.array([metrics["runtime_ms"][aname][str(n)]["p25"] for n in ns])
    p75 = np.array([metrics["runtime_ms"][aname][str(n)]["p75"] for n in ns])
    slope = float(np.polyfit(log_n, np.log(meds), 1)[0])
    ax.plot(ns, meds, "-s", color=colors[aname], lw=2, markersize=5, label=f"{aname} (~N^{slope:.1f})")
    ax.fill_between(ns, p25, p75, color=colors[aname], alpha=0.14)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks(ns); ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
ax.set_xlabel("Items N (Uniform, 12 seeds, Log)")
ax.set_ylabel("Runtime (ms, Log)")
ax.set_title("B. Empirical Scaling (Naive O(N^2) vs O(N))", fontweight="bold")
ax.grid(True, which="both", alpha=0.22)
ax.legend(loc="upper left", fontsize=7.8)

# Panel C: Pareto Frontier (Dynamic xlim so Next-Fit is never clipped + clean label offsets)
ax = axes[2]
t_ms = [metrics["runtime_ms"][a]["1000"]["med"] for a, _ in algos_fast]
u_rat = [metrics["l2_ratio_n200"]["Uniform"][a]["med"] for a, _ in algos_fast]
label_offsets = {
    "Next-Fit": (1.25, -0.015, "left"),
    "Harmonic-10": (1.25, 0.004, "left"),
    "First-Fit": (0.78, 0.008, "right"),
    "FFD": (0.78, 0.010, "right"),
    "BFD": (1.25, -0.012, "left"),
}
for (aname, _), t, r in zip(algos_fast, t_ms, u_rat):
    ax.scatter([t], [r], s=110, color=colors[aname], zorder=5)
    xm, dy, ha = label_offsets[aname]
    ax.text(t * xm, r + dy, aname, fontsize=8.8, fontweight="bold", ha=ha, va="center")
ax.set_xscale("log")
ax.set_xlim(min(t_ms) * 0.45, max(t_ms) * 4.0)
ax.set_ylim(min(u_rat) - 0.04, max(u_rat) + 0.04)
ax.set_xlabel("Runtime at N=1000 (ms, Log)")
ax.set_ylabel("Uniform Ratio vs L2 Bound (N=200)")
ax.set_title("C. Speed-vs-Quality Pareto Frontier", fontweight="bold")
ax.grid(True, which="both", alpha=0.22)

handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.005), frameon=True, fontsize=8.8)
plt.tight_layout(rect=[0, 0.09, 1, 0.94])
plt.savefig("results/binpack_benchmark.png")
print("P03 V2 done.")
