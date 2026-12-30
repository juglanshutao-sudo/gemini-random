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
    datasets = {
        "SwissRoll": make_swiss_roll(260, noise=0.05, seed=7)[0],
        "SCurve": make_s_curve(220, noise=0.05, seed=11)[0],
        "ConcentricSpheres": make_concentric_spheres(220, seed=13)[0],
    }
    algos = {
        "PCA": lambda X: fit_pca(X, 2),
        "KernelPCA(RBF)": lambda X: fit_kernel_pca_rbf(X, 2),
        "ClassicalMDS": lambda X: fit_classical_mds(X, 2),
        "Isomap(k=10)": lambda X: fit_isomap(X, 2, k_neighbors=10),
    }

    quality = {}
    for ds_name, X in datasets.items():
        quality[ds_name] = {}
        for a_name, fn in algos.items():
            times = []
            Z = None
            for _ in range(3):
                t0 = time.perf_counter()
                Z = fn(X)
                times.append((time.perf_counter() - t0) * 1000.0)
            tw = trustworthiness(X, Z, k=10)
            quality[ds_name][a_name] = {"trustworthiness_k10": round(tw, 4), "median_ms": round(float(np.median(times)), 3)}

    # Scaling sweep on SwissRoll
    ns = [80, 140, 200, 280, 360]
    scaling = {a: [] for a in algos}
    for n in ns:
        X, _ = make_swiss_roll(n, noise=0.05, seed=42)
        for a_name, fn in algos.items():
            t0 = time.perf_counter()
            fn(X)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            scaling[a_name].append({"n": n, "ms": round(dt_ms, 3)})

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w") as f:
        json.dump({"quality": quality, "scaling_swiss_roll": scaling}, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=160)
    ds_names = list(datasets.keys())
    a_names = list(algos.keys())
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    x = np.arange(len(ds_names))
    w = 0.19
    for idx, a_name in enumerate(a_names):
        vals = [quality[d][a_name]["trustworthiness_k10"] for d in ds_names]
        ax1.bar(x + (idx - 1.5) * w, vals, width=w, color=colors[idx], label=a_name)
    ax1.set_xticks(x)
    ax1.set_xticklabels(ds_names)
    ax1.set_ylim(0.65, 1.03)
    ax1.set_ylabel("Trustworthiness ($k=10$)")
    ax1.set_title("A. Local Neighborhood Preservation Across Manifolds", fontsize=11, fontweight="bold")
    ax1.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="lower right")

    for idx, a_name in enumerate(a_names):
        xs = [r["n"] for r in scaling[a_name]]
        ys = [r["ms"] for r in scaling[a_name]]
        ax2.plot(xs, ys, marker="o", color=colors[idx], linewidth=2.0, label=a_name)
    ax2.set_yscale("log")
    ax2.set_xlabel("Sample Size $N$ (Swiss Roll)")
    ax2.set_ylabel("Wall-Clock Runtime (ms, log scale)")
    ax2.set_title("B. Runtime Scaling vs Sample Size $N$", fontsize=11, fontweight="bold")
    ax2.grid(True, which="both", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 benchmark complete:", json.dumps(quality))

if __name__ == "__main__":
    run_benchmark()
