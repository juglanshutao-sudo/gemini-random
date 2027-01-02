import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dimred import (
    fit_pca, fit_kernel_pca_rbf, fit_classical_mds, fit_isomap,
    trustworthiness, make_swiss_roll, make_s_curve, make_concentric_spheres
)

def run_benchmark():
    seeds = [7, 11, 13, 19, 23]
    gens = {
        "SwissRoll": lambda s: make_swiss_roll(260, noise=0.05, seed=s)[0],
        "SCurve": lambda s: make_s_curve(260, noise=0.05, seed=s)[0],
        "ConcentricSpheres": lambda s: make_concentric_spheres(260, seed=s)[0],
    }
    algos = {
        "PCA": lambda X: fit_pca(X, 2),
        "KernelPCA(RBF)": lambda X: fit_kernel_pca_rbf(X, 2),
        "ClassicalMDS": lambda X: fit_classical_mds(X, 2),
        "Isomap(k=8)": lambda X: fit_isomap(X, 2, k_neighbors=8),
    }

    quality = {}
    for ds_name, gen in gens.items():
        quality[ds_name] = {}
        for a_name, fn in algos.items():
            tws, times = [], []
            for s in seeds:
                X = gen(s)
                t0 = time.perf_counter()
                Z = fn(X)
                times.append((time.perf_counter() - t0) * 1000.0)
                tws.append(trustworthiness(X, Z, k=10))
            quality[ds_name][a_name] = {
                "mean_trustworthiness_k10": round(float(np.mean(tws)), 4),
                "std_trustworthiness_k10": round(float(np.std(tws)), 4),
                "median_ms": round(float(np.median(times)), 3),
            }

    ns = [80, 140, 200, 280, 360]
    scaling = {a: [] for a in algos}
    for n in ns:
        X, _ = make_swiss_roll(n, noise=0.05, seed=42)
        for a_name, fn in algos.items():
            fn(X)  # warmup
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                fn(X)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scaling[a_name].append({"n": n, "median_ms": round(float(np.median(ts)), 3)})

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w") as f:
        json.dump({"seeds": len(seeds), "quality": quality, "scaling_swiss_roll": scaling}, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.4), dpi=160)
    ds_names = list(gens.keys())
    a_names = list(algos.keys())
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    x = np.arange(len(ds_names))
    w = 0.19
    for idx, a_name in enumerate(a_names):
        vals = [quality[d][a_name]["mean_trustworthiness_k10"] for d in ds_names]
        errs = [quality[d][a_name]["std_trustworthiness_k10"] for d in ds_names]
        ax1.bar(x + (idx - 1.5) * w, vals, yerr=errs, capsize=3, width=w, color=colors[idx], label=a_name)
    ax1.set_xticks(x)
    ax1.set_xticklabels(ds_names)
    ax1.set_ylim(0.0, 1.15)
    ax1.set_ylabel("Trustworthiness ($k=10$, mean ± std, 5 seeds)")
    ax1.set_title("A. Neighborhood Preservation (Note: ClassicalMDS = PCA on Euclidean)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="upper center", ncol=2, framealpha=0.92)

    for idx, a_name in enumerate(a_names):
        xs = [r["n"] for r in scaling[a_name]]
        ys = [r["median_ms"] for r in scaling[a_name]]
        ax2.plot(xs, ys, marker="o", color=colors[idx], linewidth=2.0, label=a_name)
    ax2.set_yscale("log")
    ax2.set_xlabel("Sample Size $N$ (Swiss Roll, compiled SciPy csgraph)")
    ax2.set_ylabel("Median Wall-Clock Runtime (ms, 5 runs)")
    ax2.set_title("B. Runtime Scaling vs Sample Size $N$", fontsize=10.5, fontweight="bold")
    ax2.grid(True, which="both", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper left", framealpha=0.92)

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 V2 benchmark complete:", json.dumps(quality))

if __name__ == "__main__":
    run_benchmark()
