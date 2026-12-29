"""V2 Reproducible MCMC Benchmark: matched post-warmup oracle budgets, min-ESS/max-Rhat across all dims, SD error bars."""
from __future__ import annotations
import csv
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from samplers import (
    CorrelatedBanana,
    CenteredNealFunnel,
    NonCenteredNealFunnel,
    run_rwmh,
    run_hmc,
    compute_ess,
    compute_rhat,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_all():
    # Per-target tuned step sizes for fair fixed baselines
    targets = [
        (CorrelatedBanana(b=0.25, sigma0=2.0), 1.4, 0.35),
        (CenteredNealFunnel(dim=5), 0.75, 0.18),
        (NonCenteredNealFunnel(dim=5), 1.2, 0.55),
    ]
    rows = []
    for target, rwmh_step, hmc_step in targets:
        # Matched post-warmup budget: 6000 evals (RWMH=6000 draws, HMC=600 draws * 10 leapfrog)
        samplers = [
            ("RWMH(tuned)", lambda t, s, rs=rwmh_step: run_rwmh(t, n_samples=6000, warmup=1000, step_size=rs, seed=s)),
            ("HMC(tuned)", lambda t, s, hs=hmc_step: run_hmc(t, n_samples=600, warmup=300, step_size=hs, n_leapfrog=10, dual_averaging=False, seed=s)),
            ("HMC(DualAvg)", lambda t, s: run_hmc(t, n_samples=600, warmup=300, step_size=0.2, n_leapfrog=10, dual_averaging=True, target_accept=0.8, seed=s)),
        ]
        for sname, sfn in samplers:
            all_chains = []
            min_ess_per_1k = []
            div_rates = []
            acc_rates = []
            mean_errs = []
            for seed in range(4):
                out = sfn(target, 100 + seed)
                S = out["samples"]
                all_chains.append(S)
                dim_ess = [compute_ess(S[:, d]) for d in range(target.dim)]
                min_ess_per_1k.append(min(dim_ess) / (out["post_evals"] / 1000.0))
                div_rates.append(100.0 * out["divergences"] / len(S))
                acc_rates.append(100.0 * out["accept_rate"])
                mean_errs.append(abs(float(np.mean(S[:, 0]))))
            max_rhat = max(compute_rhat([c[:, d] for c in all_chains]) for d in range(target.dim))
            rows.append({
                "target": target.name,
                "sampler": sname,
                "min_ess_per_1k_mean": round(float(np.mean(min_ess_per_1k)), 2),
                "min_ess_per_1k_sd": round(float(np.std(min_ess_per_1k, ddof=1)), 2),
                "max_rhat": round(float(max_rhat), 4),
                "accept_pct": round(float(np.mean(acc_rates)), 2),
                "div_pct": round(float(np.mean(div_rates)), 2),
                "abs_mean_err_q0": round(float(np.mean(mean_errs)), 4),
            })

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.7), dpi=140)
    tnames = [t[0].name for t in targets]
    snames = ["RWMH(tuned)", "HMC(tuned)", "HMC(DualAvg)"]
    colors = ["#64748b", "#2563eb", "#16a34a"]
    x = np.arange(len(tnames))
    w = 0.25

    for i, sname in enumerate(snames):
        means = [next(r["min_ess_per_1k_mean"] for r in rows if r["target"] == tn and r["sampler"] == sname) for tn in tnames]
        sds = [next(r["min_ess_per_1k_sd"] for r in rows if r["target"] == tn and r["sampler"] == sname) for tn in tnames]
        axes[0].bar(x + (i - 1) * w, means, yerr=sds, capsize=3, width=w, label=sname, color=colors[i])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Banana", "Centered\nFunnel", "Non-Centered\nFunnel"], fontsize=9)
    axes[0].set_ylabel("Min-Dim ESS / 1k Post-Warmup Evals")
    axes[0].set_title("Matched-Budget Efficiency (±1 SD)")
    axes[0].grid(axis="y", alpha=0.3)

    for i, sname in enumerate(snames):
        vals = [min(next(r["max_rhat"] for r in rows if r["target"] == tn and r["sampler"] == sname), 3.0) for tn in tnames]
        axes[1].bar(x + (i - 1) * w, vals, width=w, label=sname, color=colors[i])
    axes[1].axhline(1.05, color="#dc2626", ls="--", lw=1.1, label="R-hat=1.05 threshold")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Banana", "Centered\nFunnel", "Non-Centered\nFunnel"], fontsize=9)
    axes[1].set_ylabel("Max-Dim Split R-hat (Lower Better)")
    axes[1].set_title("Convergence Diagnostic (All Dims)")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.3)

    for i, sname in enumerate(snames):
        vals = [next(r["div_pct"] for r in rows if r["target"] == tn and r["sampler"] == sname) for tn in tnames]
        axes[2].bar(x + (i - 1) * w, vals, width=w, label=sname, color=colors[i])
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(["Banana", "Centered\nFunnel", "Non-Centered\nFunnel"], fontsize=9)
    axes[2].set_ylabel("Divergent Transitions (%)")
    axes[2].set_title("Hamiltonian Divergence Rate")
    axes[2].grid(axis="y", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.96), frameon=False, fontsize=9.5)
    fig.suptitle("MCMC V2 Benchmark (6,000 Post-Warmup Evals, 4 Seeds)", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(RESULTS_DIR / "mcmc_funnel_bench.png", bbox_inches="tight")
    plt.close(fig)
    print("P01 V2 complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
