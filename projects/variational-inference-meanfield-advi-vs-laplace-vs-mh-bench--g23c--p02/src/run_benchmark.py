"""Run P02 Variational Inference V1 benchmark (correlation sweep showing mean-field variance underestimation)."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from vi_methods import make_gaussian_target, make_log_prob_gaussian, run_meanfield_advi, run_laplace, run_importance_sampling, run_metropolis_hastings

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    rhos = [0.0, 0.4, 0.7, 0.9]
    dim = 4
    methods = ["Mean-Field ADVI", "Laplace Approx", "Importance Samp", "Metropolis-Hastings"]
    mean_err = {m: {str(r): [] for r in rhos} for m in methods}
    std_ratio = {m: {str(r): [] for r in rhos} for m in methods}
    ms_rho07 = {m: [] for m in methods}

    for r in rhos:
        mu, cov = make_gaussian_target(dim, r)
        true_std = np.sqrt(np.diag(cov))
        log_p, grad_lp, hess_lp = make_log_prob_gaussian(mu, cov)
        for s in range(8):
            for m, fn in [
                ("Mean-Field ADVI", lambda: run_meanfield_advi(grad_lp, dim, steps=350, seed=100 + s)),
                ("Laplace Approx", lambda: run_laplace(grad_lp, hess_lp, dim)),
                ("Importance Samp", lambda: run_importance_sampling(log_p, dim, n_samples=2500, seed=200 + s)),
                ("Metropolis-Hastings", lambda: run_metropolis_hastings(log_p, dim, n_steps=2500, burn=500, seed=300 + s)),
            ]:
                t0 = time.perf_counter()
                out = fn()
                dt = (time.perf_counter() - t0) * 1e3
                mean_err[m][str(r)].append(float(np.linalg.norm(out["mean"] - mu)))
                std_ratio[m][str(r)].append(float(np.mean(out["std"] / true_std)))
                if r == 0.7:
                    ms_rho07[m].append(dt)

    metrics = {
        "dim": dim, "rhos": rhos, "seeds": 8,
        "mean_err": {m: {str(r): qstats(mean_err[m][str(r)]) for r in rhos} for m in methods},
        "std_ratio": {m: {str(r): qstats(std_ratio[m][str(r)]) for r in rhos} for m in methods},
        "ms_rho07": {m: qstats(ms_rho07[m]) for m in methods},
    }
    json.dump(metrics, open("results/vi_metrics.json", "w"), indent=2)

    colors = {"Mean-Field ADVI": "#2563eb", "Laplace Approx": "#16a34a", "Importance Samp": "#ea580c", "Metropolis-Hastings": "#9333ea"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Posterior Inference: Mean-Field ADVI vs Laplace vs Importance Sampling vs MH (g23c P02)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    ax.axhline(1.0, color="#64748b", ls="--", lw=1.1, label="Exact Std Ratio (1.0)")
    for m in methods:
        meds = [metrics["std_ratio"][m][str(r)]["med"] for r in rhos]
        p25 = [metrics["std_ratio"][m][str(r)]["p25"] for r in rhos]
        p75 = [metrics["std_ratio"][m][str(r)]["p75"] for r in rhos]
        ax.plot(rhos, meds, "-o", lw=2, ms=5, color=colors[m], label=m)
        ax.fill_between(rhos, p25, p75, color=colors[m], alpha=0.14)
    ax.set_xticks(rhos)
    ax.set_xlabel("Posterior Correlation ρ (4D Gaussian, 8 seeds)")
    ax.set_ylabel("Estimated Std / True Std")
    ax.set_title("A. Variance Underestimation vs Correlation", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[1]
    for m in methods:
        meds = [max(metrics["mean_err"][m][str(r)]["med"], 1e-8) for r in rhos]
        ax.plot(rhos, meds, "-s", lw=2, ms=5, color=colors[m], label=m)
    ax.set_yscale("log")
    ax.set_xticks(rhos)
    ax.set_xlabel("Posterior Correlation ρ (4D Gaussian)")
    ax.set_ylabel("Posterior Mean L2 Error (Log)")
    ax.set_title("B. Posterior Mean Accuracy", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[2]
    for i, m in enumerate(methods):
        st = metrics["ms_rho07"][m]
        ax.errorbar(st["med"], i, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="o", ms=7, capsize=4, color=colors[m])
        ax.text(st["p75"] * 1.15, i, f"{st['med']:.2f} ms", va="center", fontsize=8, fontweight="bold")
    ax.set_xscale("log")
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels(methods, fontsize=8.5)
    ax.set_xlim(0.05, 400)
    ax.set_xlabel("Runtime at ρ=0.7 (ms, Log)")
    ax.set_title("C. Inference Latency (8 seeds)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8, frameon=True, bbox_to_anchor=(0.5, -0.05))
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig("results/vi_benchmark.png", dpi=160, bbox_inches="tight")
    print("P02 V1 done.")

if __name__ == "__main__":
    main()
