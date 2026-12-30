"""P02 V2 Benchmark: Mean-Field ADVI vs Full-Rank ADVI vs Laplace vs Importance Sampling vs MH (Gaussian + Non-Gaussian Banana)."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from vi_methods import (
    make_gaussian_target, make_banana_target,
    run_meanfield_advi, run_fullrank_advi, run_laplace, run_importance_sampling, run_metropolis_hastings,
)

os.makedirs("results", exist_ok=True)
rhos = [0.0, 0.4, 0.7, 0.9]
methods = ["Mean-Field ADVI", "Full-Rank ADVI", "Laplace Approx", "Importance Samp", "Metropolis-Hastings"]
dim = 4
seeds = list(range(12))

metrics = {"gaussian_std_ratio": {}, "banana_mean_err": {}, "banana_std_ratio": {}, "pareto_rho08": {}, "diagnostics": {}}
for m in methods:
    metrics["gaussian_std_ratio"][m] = {}

for rho in rhos:
    log_p, grad_p, hess_p, mu, cov = make_gaussian_target(dim, rho)
    true_std = np.sqrt(np.diag(cov))
    for m in methods:
        sratios = []
        for s in seeds:
            if m == "Mean-Field ADVI":
                out = run_meanfield_advi(grad_p, dim, steps=450, n_mc=16, seed=s)
            elif m == "Full-Rank ADVI":
                out = run_fullrank_advi(grad_p, dim, steps=500, n_mc=16, seed=s)
            elif m == "Laplace Approx":
                out = run_laplace(log_p, grad_p, hess_p, dim)
            elif m == "Importance Samp":
                out = run_importance_sampling(log_p, dim, n_samples=3000, seed=s)
            else:
                out = run_metropolis_hastings(log_p, dim, steps=3500, burn=600, seed=s)
            sratios.append(float(np.mean(out["std"] / true_std)))
        metrics["gaussian_std_ratio"][m][str(rho)] = {
            "med": float(np.median(sratios)), "p25": float(np.percentile(sratios, 25)), "p75": float(np.percentile(sratios, 75))
        }

# Panel B: Non-Gaussian 2D Banana Posterior (b=0.5) where Laplace fails!
log_b, grad_b, hess_b, mu_b, std_b = make_banana_target(b=0.5)
for m in methods:
    merrs, sratios, ess_list, acc_list = [], [], [], []
    for s in seeds:
        if m == "Mean-Field ADVI":
            out = run_meanfield_advi(grad_b, 2, steps=500, n_mc=16, seed=s)
        elif m == "Full-Rank ADVI":
            out = run_fullrank_advi(grad_b, 2, steps=500, n_mc=16, seed=s)
        elif m == "Laplace Approx":
            out = run_laplace(log_b, grad_b, hess_b, 2)
        elif m == "Importance Samp":
            out = run_importance_sampling(log_b, 2, n_samples=4000, prop_scale=3.0, seed=s)
            ess_list.append(out["ess"])
        else:
            out = run_metropolis_hastings(log_b, 2, steps=4500, burn=800, step_scale=1.1, seed=s)
            ess_list.append(out["ess"])
            acc_list.append(out["accept_rate"])
        merrs.append(float(np.linalg.norm(out["mean"] - mu_b)))
        sratios.append(float(np.mean(out["std"] / std_b)))
    metrics["banana_mean_err"][m] = {"med": float(np.median(merrs)), "p25": float(np.percentile(merrs, 25)), "p75": float(np.percentile(merrs, 75))}
    metrics["banana_std_ratio"][m] = {"med": float(np.median(sratios)), "p25": float(np.percentile(sratios, 25)), "p75": float(np.percentile(sratios, 75))}
    if ess_list:
        metrics["diagnostics"][m] = {"banana_ess_med": float(np.median(ess_list))}
        if acc_list:
            metrics["diagnostics"][m]["banana_accept_rate_med"] = float(np.median(acc_list))

# Panel C: Pareto Frontier on Banana Posterior (Mean Error vs Wall-Clock ms)
for m in methods:
    ts, errs = [], []
    for s in seeds:
        reps = 10 if m == "Laplace Approx" else 1
        t0 = time.perf_counter()
        for _ in range(reps):
            if m == "Mean-Field ADVI":
                out = run_meanfield_advi(grad_b, 2, steps=500, n_mc=16, seed=s)
            elif m == "Full-Rank ADVI":
                out = run_fullrank_advi(grad_b, 2, steps=500, n_mc=16, seed=s)
            elif m == "Laplace Approx":
                out = run_laplace(log_b, grad_b, hess_b, 2)
            elif m == "Importance Samp":
                out = run_importance_sampling(log_b, 2, n_samples=4000, prop_scale=3.0, seed=s)
            else:
                out = run_metropolis_hastings(log_b, 2, steps=4500, burn=800, step_scale=1.1, seed=s)
        ts.append((time.perf_counter() - t0) * 1000.0 / reps)
        errs.append(float(np.linalg.norm(out["mean"] - mu_b)))
    metrics["pareto_rho08"][m] = {
        "ms_med": float(np.median(ts)), "err_med": float(np.median(errs)),
        "err_p25": float(np.percentile(errs, 25)), "err_p75": float(np.percentile(errs, 75))
    }

with open("results/vi_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

colors = {"Mean-Field ADVI": "#1d63dc", "Full-Rank ADVI": "#0891b2", "Laplace Approx": "#16a34a", "Importance Samp": "#ea580c", "Metropolis-Hastings": "#9333ea"}
fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
fig.suptitle("Posterior Inference V2: Mean-Field vs Full-Rank ADVI vs Laplace vs IS vs MH (g23c P02, 12 Seeds)", fontsize=12.5, fontweight="bold")

# Panel A: Gaussian Variance Underestimation vs rho
ax = axes[0]
ax.axhline(1.0, color="#64748b", ls="--", lw=1.2, label="Exact Std Ratio (1.0)")
for m in methods:
    meds = [metrics["gaussian_std_ratio"][m][str(r)]["med"] for r in rhos]
    p25 = [metrics["gaussian_std_ratio"][m][str(r)]["p25"] for r in rhos]
    p75 = [metrics["gaussian_std_ratio"][m][str(r)]["p75"] for r in rhos]
    ax.plot(rhos, meds, "-o", color=colors[m], lw=2, markersize=5.5, label=m)
    ax.fill_between(rhos, p25, p75, color=colors[m], alpha=0.14)
ax.set_xticks(rhos)
ax.set_xlabel("Gaussian Posterior Correlation rho (4D, 12 seeds)")
ax.set_ylabel("Estimated Std / True Std")
ax.set_title("A. Variance Collapse on Correlated Gaussian", fontweight="bold")
ax.grid(True, alpha=0.25)

# Panel B: Non-Gaussian 2D Banana Posterior Mean Error (Linear, IQR)
ax = axes[1]
y_pos = np.arange(len(methods))
meds = [metrics["banana_mean_err"][m]["med"] for m in methods]
lo = [max(0.0, metrics["banana_mean_err"][m]["med"] - metrics["banana_mean_err"][m]["p25"]) for m in methods]
hi = [max(0.0, metrics["banana_mean_err"][m]["p75"] - metrics["banana_mean_err"][m]["med"]) for m in methods]
ax.barh(y_pos, meds, xerr=[lo, hi], color=[colors[m] for m in methods], alpha=0.85, capsize=4, height=0.55)
for i, v in enumerate(meds):
    ax.text(v + hi[i] + 0.05, i, f"{v:.2f}", va="center", fontsize=8.8, fontweight="bold")
ax.set_yticks(y_pos); ax.set_yticklabels(methods, fontsize=8.8)
ax.set_xlim(0, max(meds) * 1.25)
ax.set_xlabel("Posterior Mean L2 Error (Lower Better)")
ax.set_title("B. Non-Gaussian Banana Posterior (b=0.5)", fontweight="bold")
ax.grid(True, axis="x", alpha=0.25)

# Panel C: Accuracy vs Latency Pareto on Non-Gaussian Banana
ax = axes[2]
ts_all = [metrics["pareto_rho08"][m]["ms_med"] for m in methods]
offsets_c = {
    "Laplace Approx": (1.22, 0.02, "left"),
    "Importance Samp": (1.22, -0.02, "left"),
    "Metropolis-Hastings": (0.82, 0.14, "right"),
    "Mean-Field ADVI": (0.80, -0.16, "right"),
    "Full-Rank ADVI": (0.85, 0.14, "right"),
}
for m in methods:
    t_m = metrics["pareto_rho08"][m]["ms_med"]
    e_m = metrics["pareto_rho08"][m]["err_med"]
    ax.scatter([t_m], [e_m], s=110, color=colors[m], zorder=5)
    xm, dy, ha = offsets_c[m]
    ax.text(t_m * xm, e_m + dy, m, fontsize=8.5, fontweight="bold", ha=ha, va="center")
ax.set_xscale("log")
ax.set_xlim(min(ts_all) * 0.4, max(ts_all) * 3.0)
ax.set_ylim(-0.08, max(meds) * 1.2)
ax.set_xlabel("Runtime on Banana Posterior (ms, Log)")
ax.set_ylabel("Mean L2 Error (Lower Better)")
ax.set_title("C. Speed-vs-Accuracy Pareto (Non-Gaussian)", fontweight="bold")
ax.grid(True, which="both", alpha=0.22)

handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.005), frameon=True, fontsize=9)
plt.tight_layout(rect=[0, 0.09, 1, 0.94])
plt.savefig("results/vi_benchmark.png")
print("P02 V2 done.")
