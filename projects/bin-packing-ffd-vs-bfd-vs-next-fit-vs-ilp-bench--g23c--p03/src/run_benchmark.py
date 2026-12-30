"""Run P03 Bin Packing V1 benchmark."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from binpack_algos import generate_items, lower_bound_l1, pack_next_fit, pack_first_fit, pack_ffd, pack_bfd, pack_harmonic_k

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    dists = [("uniform", "Uniform [0.05,0.95]"), ("bimodal", "Bimodal"), ("triplets", "Triplets [0.25,0.50]")]
    algos = [
        ("Next-Fit (Online)", pack_next_fit),
        ("Harmonic-10 (Online)", lambda it: pack_harmonic_k(it, k=10)),
        ("First-Fit (Online)", pack_first_fit),
        ("FFD (Offline)", pack_ffd),
        ("BFD (Offline)", pack_bfd),
    ]
    ratios = {d: {a: [] for a, _ in algos} for d, _ in dists}
    for d, _ in dists:
        for s in range(15):
            items = generate_items(200, d, seed=100 + s)
            lb = max(lower_bound_l1(items), 1)
            for a, fn in algos:
                ratios[d][a].append(fn(items) / lb)

    ns = [100, 300, 600, 1000]
    scale_ms = {a: {"med": [], "p25": [], "p75": []} for a, _ in algos}
    for n in ns:
        tm = {a: [] for a, _ in algos}
        for s in range(8):
            items = generate_items(n, "uniform", seed=400 + n + s)
            for a, fn in algos:
                t0 = time.perf_counter()
                fn(items)
                tm[a].append((time.perf_counter() - t0) * 1e3)
        for a, _ in algos:
            q = qstats(tm[a])
            for k in ("med", "p25", "p75"):
                scale_ms[a][k].append(q[k])

    metrics = {
        "n_ratio": 200, "seeds": 15,
        "ratios_vs_l1": {d: {a: qstats(ratios[d][a]) for a, _ in algos} for d, _ in dists},
        "ns": ns, "scale_ms": scale_ms,
    }
    json.dump(metrics, open("results/binpack_metrics.json", "w"), indent=2)

    colors = {"Next-Fit (Online)": "#64748b", "Harmonic-10 (Online)": "#f59e0b", "First-Fit (Online)": "#ea580c", "FFD (Offline)": "#2563eb", "BFD (Offline)": "#16a34a"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("1D Bin Packing: Next-Fit vs Harmonic-10 vs First-Fit vs FFD vs BFD (g23c P03)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    ax.axhline(11.0 / 9.0, color="#dc2626", ls="--", lw=1.1, label="FFD Asymptotic Bound (11/9≈1.222)")
    offs = np.linspace(-0.28, 0.28, len(algos))
    for i, (a, _) in enumerate(algos):
        xs = np.arange(len(dists)) + offs[i]
        meds = [metrics["ratios_vs_l1"][d][a]["med"] for d, _ in dists]
        lo = [meds[j] - metrics["ratios_vs_l1"][dists[j][0]][a]["p25"] for j in range(len(dists))]
        hi = [metrics["ratios_vs_l1"][dists[j][0]][a]["p75"] - meds[j] for j in range(len(dists))]
        ax.errorbar(xs, meds, yerr=[lo, hi], fmt="o", ms=5.5, capsize=3, color=colors[a], label=a)
    ax.set_xticks(range(len(dists)))
    ax.set_xticklabels([d[1] for d in dists], fontsize=8)
    ax.set_ylabel("Bins / L1 Lower Bound (N=200)")
    ax.set_title("A. Packing Ratio Across Distributions", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[1]
    for a, _ in algos:
        ax.plot(ns, scale_ms[a]["med"], "-s", lw=2, ms=5, color=colors[a], label=a)
        ax.fill_between(ns, scale_ms[a]["p25"], scale_ms[a]["p75"], color=colors[a], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xlabel("Items N (Uniform, 8 seeds)")
    ax.set_ylabel("Runtime (ms, Log, IQR)")
    ax.set_title("B. Runtime Scaling (O(N) vs O(N^2))", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[2]
    names = [a for a, _ in algos]
    u_meds = [metrics["ratios_vs_l1"]["uniform"][a]["med"] for a in names]
    t_ms = [scale_ms[a]["med"][-1] for a in names]
    for i, a in enumerate(names):
        ax.scatter(t_ms[i], u_meds[i], s=95, color=colors[a], label=a)
        ax.text(t_ms[i] * 1.15, u_meds[i], a.split(" ")[0], va="center", fontsize=8, fontweight="bold")
    ax.set_xscale("log")
    ax.set_xlim(0.05, max(t_ms) * 6)
    ax.set_xlabel("Runtime at N=1000 (ms, Log)")
    ax.set_ylabel("Uniform Ratio vs L1 (Lower Better)")
    ax.set_title("C. Speed-vs-Quality Pareto Frontier", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8, frameon=True, bbox_to_anchor=(0.5, -0.06))
    plt.tight_layout(rect=[0, 0.09, 1, 0.94])
    plt.savefig("results/binpack_benchmark.png", dpi=160, bbox_inches="tight")
    print("P03 V1 done.")

if __name__ == "__main__":
    main()
