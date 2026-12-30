import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from kde_selectors import bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv, kde_evaluate

def norm_pdf(x, mu, sd):
    return np.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * np.sqrt(2.0 * np.pi))

def run_benchmark():
    distributions = {
        "Gaussian": (
            lambda rng, n: rng.normal(0.0, 1.0, n),
            lambda g: norm_pdf(g, 0.0, 1.0),
            np.linspace(-4.5, 4.5, 400),
        ),
        "BimodalMix": (
            lambda rng, n: np.where(rng.random(n) < 0.5, rng.normal(-2.0, 0.45, n), rng.normal(2.0, 0.45, n)),
            lambda g: 0.5 * norm_pdf(g, -2.0, 0.45) + 0.5 * norm_pdf(g, 2.0, 0.45),
            np.linspace(-4.5, 4.5, 400),
        ),
        "ClawTrimodal": (
            lambda rng, n: np.concatenate([rng.normal(-2.2, 0.3, n // 3), rng.normal(0.0, 0.25, n // 3), rng.normal(2.2, 0.3, n - 2 * (n // 3))]),
            lambda g: (norm_pdf(g, -2.2, 0.3) + norm_pdf(g, 0.0, 0.25) + norm_pdf(g, 2.2, 0.3)) / 3.0,
            np.linspace(-4.5, 4.5, 400),
        ),
    }
    selectors = {
        "Silverman": bw_silverman,
        "Scott": bw_scott,
        "SheatherJones": bw_sheather_jones,
        "LSCV": bw_loocv_lscv,
    }
    n_samples = 240
    seeds = list(range(12))
    results = {"n": n_samples, "distributions": {}}
    for dname, (sampler, true_pdf, grid) in distributions.items():
        y_true = true_pdf(grid)
        dres = {}
        for sname, sfn in selectors.items():
            ises, bws, ts = [], [], []
            for sd in seeds:
                x = sampler(np.random.default_rng(100 + sd), n_samples)
                t0 = time.perf_counter()
                h = sfn(x)
                ts.append((time.perf_counter() - t0) * 1000.0)
                y_hat = kde_evaluate(x, grid, h)
                ise = float(np.trapezoid((y_hat - y_true) ** 2, grid)) if hasattr(np, "trapezoid") else float(np.trapz((y_hat - y_true) ** 2, grid))
                ises.append(ise); bws.append(h)
            dres[sname] = {
                "ise_mean": float(np.mean(ises)),
                "ise_std": float(np.std(ises)),
                "bw_mean": float(np.mean(bws)),
                "time_ms_median": float(np.median(ts)),
            }
        results["distributions"][dname] = dres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.6), dpi=140)
    colors = {"Silverman": "#7f7f7f", "Scott": "#1f77b4", "SheatherJones": "#2ca02c", "LSCV": "#d62728"}
    ax = axes[0]
    dnames = list(distributions.keys())
    x = np.arange(len(dnames))
    w = 0.2
    for idx, (sname, col) in enumerate(colors.items()):
        ys = [results["distributions"][d][sname]["ise_mean"] for d in dnames]
        es = [results["distributions"][d][sname]["ise_std"] for d in dnames]
        ax.bar(x + (idx - 1.5) * w, ys, w, yerr=es, capsize=3, color=col, label=sname)
    ax.set_xticks(x); ax.set_xticklabels(dnames)
    ax.set_ylabel("Integrated Squared Error (ISE, ±1 SD)")
    ax.set_title("A. Density Accuracy Across Regimes (n=240, 12 seeds)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.5)

    ax = axes[1]
    sampler, true_pdf, grid = distributions["ClawTrimodal"]
    sample = sampler(np.random.default_rng(100), n_samples)
    ax.plot(grid, true_pdf(grid), "k-", linewidth=2.2, label="True Density")
    for sname, col in colors.items():
        h = selectors[sname](sample)
        ax.plot(grid, kde_evaluate(sample, grid, h), color=col, linewidth=1.7, label=f"{sname} (h={h:.2f})")
    ax.set_title("B. ClawTrimodal Fit Comparison")
    ax.set_xlabel("x"); ax.set_ylabel("Density")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    fig.suptitle("KDE Bandwidth Selectors Benchmark (Silverman vs Scott vs Sheather-Jones vs LSCV)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P02 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
