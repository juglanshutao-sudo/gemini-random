"""Run P02 SSL V2 benchmark (includes LapSVM + fair RBF Self-Training + matched splits)."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ssl_methods import make_dataset, label_propagation, label_spreading, laplacian_svm, self_training_rbf, supervised_knn

def sample_labeled_mask(y: np.ndarray, frac: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    mask = np.zeros(len(y), dtype=bool)
    for c in np.unique(y):
        idx = np.where(y == c)[0]
        k = max(2, int(round(frac * len(idx))))
        mask[rng.choice(idx, size=k, replace=False)] = True
    return mask

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    regimes = [("moons", "Two Moons"), ("circles", "Concentric Circles"), ("blobs", "Gaussian Blobs")]
    methods = [
        ("Label Prop", label_propagation),
        ("Label Spreading", label_spreading),
        ("LapSVM (LapRLS)", laplacian_svm),
        ("Self-Train (RBF)", self_training_rbf),
        ("Supervised k-NN", supervised_knn),
    ]
    seeds = list(range(12))
    reg_acc = {rk: {m: [] for m, _ in methods} for rk, _ in regimes}
    for rk, _ in regimes:
        for s in seeds:
            X, y = make_dataset(rk, n=240, seed=100 + s)
            mask = sample_labeled_mask(y, 0.05, seed=200 + s)
            for m, fn in methods:
                pred = fn(X, y, mask)
                reg_acc[rk][m].append(float(np.mean(pred[~mask] == y[~mask])))

    fracs = [0.02, 0.05, 0.10, 0.20]
    frac_acc = {m: {str(f): [] for f in fracs} for m, _ in methods}
    ms_moons = {m: [] for m, _ in methods}
    for f in fracs:
        for s in seeds:
            X, y = make_dataset("moons", n=240, seed=100 + s)
            mask = sample_labeled_mask(y, f, seed=200 + s)
            for m, fn in methods:
                t0 = time.perf_counter()
                pred = fn(X, y, mask)
                dt = (time.perf_counter() - t0) * 1e3
                frac_acc[m][str(f)].append(float(np.mean(pred[~mask] == y[~mask])))
                if f == 0.05:
                    ms_moons[m].append(dt)

    metrics = {
        "n_samples": 240, "seeds": len(seeds), "fracs": fracs,
        "reg_acc_5pct": {rk: {m: qstats(reg_acc[rk][m]) for m, _ in methods} for rk, _ in regimes},
        "frac_acc_moons": {m: {str(f): qstats(frac_acc[m][str(f)]) for f in fracs} for m, _ in methods},
        "ms_moons_5pct": {m: qstats(ms_moons[m]) for m, _ in methods},
    }
    with open("results/ssl_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    colors = {"Label Prop": "#2563eb", "Label Spreading": "#16a34a", "LapSVM (LapRLS)": "#9333ea", "Self-Train (RBF)": "#ea580c", "Supervised k-NN": "#64748b"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Semi-Supervised Learning V2: Label Prop vs Spreading vs LapSVM vs RBF Self-Training (g22b P02)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    ax.axhline(0.50, color="#dc2626", ls="--", lw=1.0, label="Chance (0.50)")
    offs = np.linspace(-0.30, 0.30, len(methods))
    for i, (m, _) in enumerate(methods):
        xs = np.arange(len(regimes)) + offs[i]
        meds = [metrics["reg_acc_5pct"][rk][m]["med"] for rk, _ in regimes]
        lo = [meds[j] - metrics["reg_acc_5pct"][regimes[j][0]][m]["p25"] for j in range(len(regimes))]
        hi = [metrics["reg_acc_5pct"][regimes[j][0]][m]["p75"] - meds[j] for j in range(len(regimes))]
        ax.errorbar(xs, meds, yerr=[lo, hi], fmt="o", ms=5.5, capsize=3, color=colors[m], label=m)
    ax.set_xticks(range(len(regimes)))
    ax.set_xticklabels([r[1] for r in regimes], fontsize=8.5)
    ax.set_ylabel("Unlabeled Accuracy (N=240, 5% Labeled)")
    ax.set_ylim(0.45, 1.03)
    ax.set_title("A. Regimes (12 seeds, Median + IQR)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[1]
    xp = [f * 100 for f in fracs]
    for m, _ in methods:
        meds = [metrics["frac_acc_moons"][m][str(f)]["med"] for f in fracs]
        ax.plot(xp, meds, "-o", lw=1.9, ms=5, color=colors[m], label=m)
    ax.set_xticks(xp)
    ax.set_xlabel("Labeled Fraction (%)")
    ax.set_ylabel("Unlabeled Accuracy (Two Moons)")
    ax.set_ylim(0.70, 1.02)
    ax.set_title("B. Label Efficiency (Matched Splits, 12 seeds)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[2]
    names = [m for m, _ in methods]
    for i, m in enumerate(names):
        st = metrics["ms_moons_5pct"][m]
        ax.errorbar(st["med"], i, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="o", ms=7, capsize=4, color=colors[m])
        ax.text(st["p75"] * 1.15, i, f"{st['med']:.2f} ms", va="center", fontsize=8, fontweight="bold")
    ax.set_xscale("log")
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=8.5)
    ax.set_xlabel("Runtime on Two Moons (N=240, 5% labeled, ms)")
    ax.set_xlim(0.05, 45)
    ax.set_title("C. Single-Run Latency (Median + IQR)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    handles, labels = [], []
    seen = set()
    for ax_i in axes:
        for h, l in zip(*ax_i.get_legend_handles_labels()):
            if l not in seen:
                seen.add(l)
                handles.append(h); labels.append(l)
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8, frameon=True, bbox_to_anchor=(0.5, -0.05))
    plt.tight_layout(rect=[0, 0.09, 1, 0.94])
    plt.savefig("results/ssl_benchmark.png", dpi=160, bbox_inches="tight")
    print("P02 V2 benchmark done.")

if __name__ == "__main__":
    main()
