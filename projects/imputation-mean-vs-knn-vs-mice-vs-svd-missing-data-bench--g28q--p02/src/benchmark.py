import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from imputers import mean_impute, knn_impute, mice_ridge_impute, soft_svd_impute

METHODS = {
    "Mean": mean_impute,
    "kNN(k=5)": lambda X: knn_impute(X, k=5),
    "IterRidge": lambda X: mice_ridge_impute(X, max_iter=10, alpha=1.0),
    "SoftSVD": lambda X: soft_svd_impute(X, max_iter=35, lam=1.5),
}

def make_linear_lowrank(n, d, rng):
    return rng.normal(0, 1.0, size=(n, 3)) @ rng.normal(0, 1.0, size=(3, d)) + rng.normal(0, 0.35, size=(n, d))

def make_nonlinear_clusters(n, d, rng):
    # 4 nonlinear clusters where local kNN shines over global linear models
    centers = rng.uniform(-3.0, 3.0, size=(4, d))
    labels = rng.integers(0, 4, size=n)
    t = rng.uniform(-1.0, 1.0, size=(n, 1))
    X = centers[labels] + np.hstack([np.sin(2.5 * t), np.cos(2.5 * t), t ** 2, np.zeros((n, d - 3))]) + rng.normal(0, 0.25, size=(n, d))
    return X

def apply_mask(X, mechanism, rate, rng):
    n, d = X.shape
    mask = np.zeros((n, d), dtype=bool)
    if mechanism == "MCAR":
        mask = rng.random((n, d)) < rate
    elif mechanism == "MAR":
        logits = 1.6 * (X[:, 0] - np.mean(X[:, 0])) / (np.std(X[:, 0]) + 1e-9)
        probs = np.clip((1.0 / (1.0 + np.exp(-logits))) * rate * 2.0, 0.02, 0.85)
        for j in range(1, d):
            mask[:, j] = rng.random(n) < probs
    elif mechanism == "MNAR":
        for j in range(d):
            z = (X[:, j] - np.mean(X[:, j])) / (np.std(X[:, j]) + 1e-9)
            p = np.clip((1.0 / (1.0 + np.exp(-1.5 * z))) * rate * 2.0, 0.02, 0.85)
            mask[:, j] = rng.random(n) < p
    for i in range(n):
        if np.all(mask[i]): mask[i, 0] = False
    for j in range(d):
        if np.all(mask[:, j]): mask[0, j] = False
    X_miss = X.copy()
    X_miss[mask] = np.nan
    return X_miss, mask

def run_benchmark():
    regimes = [
        ("Linear_MCAR", make_linear_lowrank, "MCAR"),
        ("Linear_MAR", make_linear_lowrank, "MAR"),
        ("Linear_MNAR", make_linear_lowrank, "MNAR"),
        ("Cluster_MAR", make_nonlinear_clusters, "MAR"),
    ]
    seeds = list(range(10, 20))  # 10 seeds
    results = {"regimes": {}}
    # Warmup
    Xw, _ = apply_mask(make_linear_lowrank(60, 10, np.random.default_rng(0)), "MCAR", 0.25, np.random.default_rng(0))
    for mfn in METHODS.values():
        _ = mfn(Xw)

    for rname, gen, mech in regimes:
        rres = {}
        for mname, mfn in METHODS.items():
            nrmses, times = [], []
            for sd in seeds:
                rng = np.random.default_rng(sd)
                X_true = gen(180, 10, rng)
                X_miss, mask = apply_mask(X_true, mech, 0.25, rng)
                t0 = time.perf_counter()
                X_imp = mfn(X_miss)
                times.append((time.perf_counter() - t0) * 1000.0)
                err = X_imp[mask] - X_true[mask]
                nrmse = float(np.sqrt(np.mean(err ** 2)) / (np.std(X_true[mask]) + 1e-12))
                nrmses.append(nrmse)
            rres[mname] = {
                "nrmse_mean": float(np.mean(nrmses)),
                "nrmse_std": float(np.std(nrmses)),
                "time_ms_median": float(np.median(times)),
                "time_ms_iqr": float(np.percentile(times, 75) - np.percentile(times, 25)),
            }
        results["regimes"][rname] = rres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), dpi=140)
    mnames = list(METHODS.keys())
    colors = ["#7f7f7f", "#1f77b4", "#2ca02c", "#d62728"]
    rnames = [r[0] for r in regimes]
    x = np.arange(len(rnames))
    w = 0.19

    ax = axes[0]
    for i, mname in enumerate(mnames):
        means = [results["regimes"][r][mname]["nrmse_mean"] for r in rnames]
        stds = [results["regimes"][r][mname]["nrmse_std"] for r in rnames]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=mname, color=colors[i])
    ax.set_xticks(x)
    ax.set_xticklabels(["Lin-MCAR", "Lin-MAR", "Lin-MNAR", "Cluster-MAR"], fontsize=9.5)
    ax.set_ylabel("NRMSE = RMSE / std(X_masked) (±1 SD)")
    ax.set_title("A. Imputation NRMSE (Linear & Nonlinear Clusters, 10 seeds)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    t_vals = [results["regimes"]["Linear_MAR"][m]["time_ms_median"] for m in mnames]
    t_iqrs = [results["regimes"]["Linear_MAR"][m]["time_ms_iqr"] / 2.0 for m in mnames]
    x_pos = np.arange(len(mnames))
    ax.errorbar(x_pos, t_vals, yerr=t_iqrs, fmt="o", markersize=8, capsize=5, color="#1f77b4", linewidth=2)
    for xi, v in zip(x_pos, t_vals):
        ax.text(xi, v * 1.25, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(mnames, fontsize=9.5)
    ax.set_ylim(min(t_vals) * 0.4, max(t_vals) * 3.0)
    ax.set_ylabel("Median Runtime ms ± IQR/2 (log)")
    ax.set_title("B. Vectorized Runtime Comparison (180x10, Linear_MAR)")
    ax.grid(True, axis="y", alpha=0.3)

    fig.suptitle("Missing-Data Imputation Benchmark (V2: Vectorized kNN, Convex SoftSVD, Nonlinear Regime)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P02 V2 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
