"""Run P01 Community Detection V1 benchmark."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from community_algos import generate_sbm, modularity, nmi_score, louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    regimes = [
        ("clear_sbm", "Clear SBM (p_out=0.04)", 14, 3, 0.55, 0.04),
        ("noisy_sbm", "Noisy SBM (p_out=0.14)", 14, 3, 0.50, 0.14),
        ("4block_sbm", "4-Block SBM (p_out=0.08)", 12, 4, 0.55, 0.08),
    ]
    algos = [
        ("Louvain", lambda adj, k, s: louvain_detect(adj, seed=s)),
        ("Label Prop", lambda adj, k, s: label_propagation_detect(adj, seed=s)),
        ("Girvan-Newman", lambda adj, k, s: girvan_newman_detect(adj, max_splits=k + 2)),
        ("Spectral Mod", lambda adj, k, s: spectral_modularity_detect(adj, k=k, seed=s)),
    ]
    seeds = list(range(10))
    nmi_res = {rk: {a: [] for a, _ in algos} for rk, *_ in regimes}
    mod_res = {rk: {a: [] for a, _ in algos} for rk, *_ in regimes}

    for rk, _, npb, nb, pin, pout in regimes:
        for s in seeds:
            adj, y = generate_sbm(npb, nb, pin, pout, seed=100 + s)
            for a, fn in algos:
                pred = fn(adj, nb, 1000 + s)
                nmi_res[rk][a].append(nmi_score(y, pred))
                mod_res[rk][a].append(modularity(adj, pred))

    ns = [24, 36, 48, 60]
    scale_ms = {a: {"med": [], "p25": [], "p75": []} for a, _ in algos}
    for n in ns:
        tm = {a: [] for a, _ in algos}
        for s in range(6):
            adj, _ = generate_sbm(n // 3, 3, 0.45, 0.06, seed=500 + n + s)
            for a, fn in algos:
                t0 = time.perf_counter()
                fn(adj, 3, 2000 + s)
                tm[a].append((time.perf_counter() - t0) * 1e3)
        for a, _ in algos:
            q = qstats(tm[a])
            for fld in ("med", "p25", "p75"):
                scale_ms[a][fld].append(q[fld])

    metrics = {
        "seeds": len(seeds),
        "nmi": {rk: {a: qstats(nmi_res[rk][a]) for a, _ in algos} for rk, *_ in regimes},
        "modularity": {rk: {a: qstats(mod_res[rk][a]) for a, _ in algos} for rk, *_ in regimes},
        "ns": ns, "scale_ms": scale_ms,
    }
    json.dump(metrics, open("results/community_metrics.json", "w"), indent=2)

    colors = {"Louvain": "#2563eb", "Label Prop": "#16a34a", "Girvan-Newman": "#ea580c", "Spectral Mod": "#9333ea"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Community Detection: Louvain vs Label Prop vs Girvan-Newman vs Spectral Modularity (g23c P01)", fontsize=11.5, fontweight="bold")

    offs = np.linspace(-0.25, 0.25, len(algos))
    for panel_idx, (metric_key, ylabel, title) in enumerate([("nmi", "NMI vs Ground Truth (Median + IQR)", "A. Community Recovery NMI (10 seeds)"), ("modularity", "Modularity Q (Median + IQR)", "B. Achieved Modularity Q (10 seeds)")]):
        ax = axes[panel_idx]
        for i, (a, _) in enumerate(algos):
            xs = np.arange(len(regimes)) + offs[i]
            meds = [metrics[metric_key][rk][a]["med"] for rk, *_ in regimes]
            lo = [meds[j] - metrics[metric_key][regimes[j][0]][a]["p25"] for j in range(len(regimes))]
            hi = [metrics[metric_key][regimes[j][0]][a]["p75"] - meds[j] for j in range(len(regimes))]
            ax.errorbar(xs, meds, yerr=[lo, hi], fmt="o", ms=6, capsize=3, color=colors[a], label=a)
        ax.set_xticks(range(len(regimes)))
        ax.set_xticklabels([r[1] for r in regimes], fontsize=8)
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.grid(alpha=0.25)

    ax = axes[2]
    for a, _ in algos:
        ax.plot(ns, scale_ms[a]["med"], "-s", lw=2, ms=5, color=colors[a], label=a)
        ax.fill_between(ns, scale_ms[a]["p25"], scale_ms[a]["p75"], color=colors[a], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xlabel("Vertices N (3-Block SBM, 6 seeds)")
    ax.set_ylabel("Single-Thread Runtime (ms, Log)")
    ax.set_title("C. Runtime Scaling", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, -0.05))
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig("results/community_benchmark.png", dpi=160, bbox_inches="tight")
    print("P01 V1 done.")

if __name__ == "__main__":
    main()
