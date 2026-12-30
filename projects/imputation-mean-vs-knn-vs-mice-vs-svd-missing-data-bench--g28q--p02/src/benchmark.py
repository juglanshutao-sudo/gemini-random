import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from imputers import mean_impute, knn_impute, mice_ridge_impute, soft_svd_impute

METHODS = {
    "Mean": mean_impute,
    "kNN(k=5)": lambda X: knn_impute(X, k=5),
    "MICE-Ridge": lambda X: mice_ridge_impute(X, max_iter=8, alpha=1.0),
    "SoftSVD": lambda X: soft_svd_impute(X, rank=3, max_iter=25, lam=0.5),
}

def make_correlated_data(n, d, rank, rng):
    L = rng.normal(0, 1.0, size=(n, rank))
    W = rng.normal(0, 1.0, size=(rank, d))
    X = L @ W + rng.normal(0, 0.35, size=(n, d))
    return X

def apply_mask(X, mechanism, rate, rng):
    n, d = X.shape
    mask = np.zeros((n, d), dtype=bool)
    if mechanism == "MCAR":
        mask = rng.random((n, d)) < rate
    elif mechanism == "MAR":
        # Missingness in cols 1..d-1 depends on observed col 0
        logits = 1.6 * (X[:, 0] - np.mean(X[:, 0])) / (np.std(X[:, 0]) + 1e-9)
        probs = 1.0 / (1.0 + np.exp(-logits))
        probs = probs * (rate / np.mean(probs))
        probs = np.clip(probs, 0.02, 0.9)
        for j in range(1, d):
            mask[:, j] = rng.random(n) < probs
    elif mechanism == "MNAR":
        # High values more likely to be missing
        for j in range(d):
            z = (X[:, j] - np.mean(X[:, j])) / (np.std(X[:, j]) + 1e-9)
            p = 1.0 / (1.0 + np.exp(-1.5 * z))
            p = np.clip(p * (rate / np.mean(p)), 0.02, 0.9)
            mask[:, j] = rng.random(n) < p
    # Ensure no full-missing row or column
    for i in range(n):
        if np.all(mask[i]):
            mask[i, 0] = False
    for j in range(d):
        if np.all(mask[:, j]):
            mask[0, j] = False
    X_miss = X.copy()
    X_miss[mask] = np.nan
    return X_miss, mask

def run_benchmark():
    mechanisms = ["MCAR", "MAR", "MNAR"]
    seeds = [11, 22, 33, 44, 55]
    results = {"mechanisms": {}}
    for mech in mechanisms:
        mres = {}
        for mname, mfn in METHODS.items():
            nrmses, times = [], []
            for sd in seeds:
                rng = np.random.default_rng(sd)
                X_true = make_correlated_data(180, 10, rank=3, rng=rng)
                X_miss, mask = apply_mask(X_true, mech, 0.25, rng)
                t0 = time.perf_counter()
                X_imp = mfn(X_miss)
                times.append((time.perf_counter() - t0) * 1000.0)
                err = X_imp[mask] - X_true[mask]
                nrmse = float(np.sqrt(np.mean(err ** 2)) / (np.std(X_true[mask]) + 1e-12))
                nrmses.append(nrmse)
            mres[mname] = {
                "nrmse_mean": float(np.mean(nrmses)),
                "nrmse_std": float(np.std(nrmses)),
                "time_ms_median": float(np.median(times)),
            }
        results["mechanisms"][mech] = mres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=140)
    mnames = list(METHODS.keys())
    colors = ["#7f7f7f", "#1f77b4", "#2ca02c", "#d62728"]
    x = np.arange(len(mechanisms))
    w = 0.19

    ax = axes[0]
    for i, mname in enumerate(mnames):
        means = [results["mechanisms"][mech][mname]["nrmse_mean"] for mech in mechanisms]
        stds = [results["mechanisms"][mech][mname]["nrmse_std"] for mech in mechanisms]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=mname, color=colors[i])
    ax.set_xticks(x)
    ax.set_xticklabels(mechanisms, fontsize=10)
    ax.set_ylabel("Normalized RMSE (lower is better)")
    ax.set_title("A. Imputation NRMSE Across Missingness Mechanisms (25% missing, 5 seeds)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    t_vals = [results["mechanisms"]["MAR"][m]["time_ms_median"] for m in mnames]
    bars = ax.bar(mnames, t_vals, color=colors)
    for bar, v in zip(bars, t_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1.03, f"{v:.1f} ms", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_title("B. Runtime Comparison (MAR, 180x10 Matrix)")
    ax.set_ylim(0, max(t_vals) * 1.2)
    ax.grid(True, axis="y", alpha=0.3)

    fig.suptitle("Missing-Data Imputation Benchmark: Mean vs kNN vs MICE-Ridge vs SoftSVD (V1)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P02 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
