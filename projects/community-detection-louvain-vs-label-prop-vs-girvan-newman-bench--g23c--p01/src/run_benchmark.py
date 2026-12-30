"""P01 V2 Benchmark: k-Free Community Detection (2-Phase Louvain, LPA, GN, Spectral Modularity)."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from community_algos import (
    generate_sbm, modularity, nmi_score,
    louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect,
)

os.makedirs("results", exist_ok=True)
algos = ["Louvain (2-Phase)", "Label Prop", "Girvan-Newman", "Spectral (k-free)"]

def run_algo(name, adj, seed):
    if name == "Louvain (2-Phase)":
        return louvain_detect(adj, seed=seed)
    if name == "Label Prop":
        return label_propagation_detect(adj, seed=seed)
    if name == "Girvan-Newman":
        return girvan_newman_detect(adj, max_splits=8)
    return spectral_modularity_detect(adj, k=None, k_max=6, seed=seed)

regimes = [
    ("Clear SBM\n(3x14, p_out=0.04)", [14, 14, 14], 0.55, 0.04),
    ("Noisy SBM\n(3x14, p_out=0.14)", [14, 14, 14], 0.50, 0.14),
    ("Unequal SBM\n(24/12/6, p_out=0.06)", [24, 12, 6], 0.55, 0.06),
]

metrics = {"protocol": "all_k_free_15_seeds", "nmi": {}, "k_hat": {}, "collapse_rate": {}, "runtime_ms": {}}
seeds = list(range(15))
for rname, sizes, pin, pout in regimes:
    rkey = rname.replace("\n", " ")
    metrics["nmi"][rkey] = {}
    metrics["k_hat"][rkey] = {}
    metrics["collapse_rate"][rkey] = {}
    for a in algos:
        nmis, ks = [], []
        for s in seeds:
            adj, y = generate_sbm(sizes, pin, pout, seed=100 + s)
            pred = run_algo(a, adj, seed=s)
            nmis.append(nmi_score(y, pred))
            ks.append(len(set(pred)))
        metrics["nmi"][rkey][a] = {"med": float(np.median(nmis)), "p25": float(np.percentile(nmis, 25)), "p75": float(np.percentile(nmis, 75))}
        metrics["k_hat"][rkey][a] = {"med": float(np.median(ks)), "p25": float(np.percentile(ks, 25)), "p75": float(np.percentile(ks, 75))}
        metrics["collapse_rate"][rkey][a] = float(np.mean([1.0 if k == 1 else 0.0 for k in ks]))

ns = [24, 36, 48, 60, 72]
for a in algos:
    metrics["runtime_ms"][a] = {}
    for n in ns:
        ts = []
        for s in range(10):
            adj, _ = generate_sbm([n // 3] * 3, 0.5, 0.06, seed=300 + s)
            reps = 5 if a != "Girvan-Newman" else 1
            t0 = time.perf_counter()
            for _ in range(reps):
                run_algo(a, adj, seed=s)
            ts.append((time.perf_counter() - t0) * 1000.0 / reps)
        metrics["runtime_ms"][a][str(n)] = {"med": float(np.median(ts)), "p25": float(np.percentile(ts, 25)), "p75": float(np.percentile(ts, 75))}

with open("results/community_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

colors = {"Louvain (2-Phase)": "#1d63dc", "Label Prop": "#16a34a", "Girvan-Newman": "#ea580c", "Spectral (k-free)": "#9333ea"}
fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
fig.suptitle("Community Detection (All k-Free, 15 Seeds): 2-Phase Louvain vs LPA vs Girvan-Newman vs Spectral (g23c P01 V2)", fontsize=12.5, fontweight="bold")

x = np.arange(len(regimes))
offsets = [-0.24, -0.08, 0.08, 0.24]
rkeys = [r[0].replace("\n", " ") for r in regimes]
rlabels = [r[0] for r in regimes]

# Panel A: NMI
ax = axes[0]
for a, off in zip(algos, offsets):
    meds = [metrics["nmi"][rk][a]["med"] for rk in rkeys]
    lo = [max(0.0, metrics["nmi"][rk][a]["med"] - metrics["nmi"][rk][a]["p25"]) for rk in rkeys]
    hi = [max(0.0, metrics["nmi"][rk][a]["p75"] - metrics["nmi"][rk][a]["med"]) for rk in rkeys]
    ax.errorbar(x + off, meds, yerr=[lo, hi], fmt="o", color=colors[a], capsize=3.5, markersize=6.5, label=a)
ax.annotate("LPA collapses\n(k_hat=1, Q=0)", xy=(1 - 0.08, 0.02), xytext=(0.68, 0.22),
            arrowprops=dict(arrowstyle="->", color="#16a34a", lw=1.1), fontsize=8.5, color="#16a34a", fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(rlabels, fontsize=8.8)
ax.set_ylim(-0.06, 1.08)
ax.set_ylabel("NMI vs Ground Truth (Median + IQR)")
ax.set_title("A. Community Recovery (k-Free Protocol)", fontweight="bold")
ax.grid(True, alpha=0.25)

# Panel B: Estimated k_hat vs True k=3
ax = axes[1]
ax.axhline(3.0, color="#dc2626", ls="--", lw=1.2, label="True k = 3")
for a, off in zip(algos, offsets):
    meds = [metrics["k_hat"][rk][a]["med"] for rk in rkeys]
    lo = [max(0.0, metrics["k_hat"][rk][a]["med"] - metrics["k_hat"][rk][a]["p25"]) for rk in rkeys]
    hi = [max(0.0, metrics["k_hat"][rk][a]["p75"] - metrics["k_hat"][rk][a]["med"]) for rk in rkeys]
    ax.errorbar(x + off, meds, yerr=[lo, hi], fmt="s", color=colors[a], capsize=3.5, markersize=6)
ax.set_xticks(x); ax.set_xticklabels(rlabels, fontsize=8.8)
ax.set_ylim(0.4, 5.6)
ax.set_ylabel("Detected Community Count k_hat (Median + IQR)")
ax.set_title("B. Model Selection Accuracy (True k=3)", fontweight="bold")
ax.grid(True, alpha=0.25)
ax.legend(loc="upper left", fontsize=8.5)

# Panel C: Log-log runtime scaling with empirical slope
ax = axes[2]
log_n = np.log(np.array(ns, dtype=float))
for a in algos:
    meds = np.array([metrics["runtime_ms"][a][str(n)]["med"] for n in ns])
    p25 = np.array([metrics["runtime_ms"][a][str(n)]["p25"] for n in ns])
    p75 = np.array([metrics["runtime_ms"][a][str(n)]["p75"] for n in ns])
    slope = float(np.polyfit(log_n, np.log(meds), 1)[0])
    ax.plot(ns, meds, "-s", color=colors[a], lw=2, markersize=5.5, label=f"{a} (~N^{slope:.1f})")
    ax.fill_between(ns, p25, p75, color=colors[a], alpha=0.14)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks(ns); ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
ax.set_xlabel("Vertices N (3-Block SBM, 10 seeds, Log)")
ax.set_ylabel("Runtime (ms, Log)")
ax.set_title("C. Empirical Runtime Scaling (Log-Log)", fontweight="bold")
ax.grid(True, which="both", alpha=0.2)
ax.legend(loc="upper left", fontsize=8)

handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), frameon=True, fontsize=9.5)
plt.tight_layout(rect=[0, 0.07, 1, 0.94])
plt.savefig("results/community_benchmark.png")
print("P01 V2 done.")
