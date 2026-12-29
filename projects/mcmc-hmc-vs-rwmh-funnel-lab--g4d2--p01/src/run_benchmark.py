"""Reproducible benchmark for RWMH vs HMC vs Dual-Averaging HMC."""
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
    targets = [
        CorrelatedBanana(b=0.25, sigma0=2.0),
        CenteredNealFunnel(dim=5),
        NonCenteredNealFunnel(dim=5),
    ]
    samplers = [
        ("RWMH", lambda t, s: run_rwmh(t, n_samples=1200, warmup=400, step_size=0.65, seed=s)),
        ("HMC(fixed)", lambda t, s: run_hmc(t, n_samples=600, warmup=300, step_size=0.18, n_leapfrog=10, dual_averaging=False, seed=s)),
        ("HMC(DualAvg)", lambda t, s: run_hmc(t, n_samples=600, warmup=300, step_size=0.18, n_leapfrog=10, dual_averaging=True, target_accept=0.8, seed=s)),
    ]
    rows = []
    chains_store = {}
    for target in targets:
        for sname, sfn in samplers:
            c0_list = []
            ess_list = []
            ess_per_1k = []
            div_rates = []
            acc_rates = []
            mean_errs = []
            for seed in range(4):
                out = sfn(target, 100 + seed)
                c0 = out["samples"][:, 0]
                c0_list.append(c0)
                ess = compute_ess(c0)
                ess_list.append(ess)
                ess_per_1k.append(ess / (out["grad_evals"] / 1000.0))
                div_rates.append(100.0 * out["divergences"] / len(c0))
                acc_rates.append(100.0 * out["accept_rate"])
                mean_errs.append(abs(float(np.mean(c0))))
            rhat = compute_rhat(c0_list)
            row = {
                "target": target.name,
                "sampler": sname,
                "ess_mean": round(float(np.mean(ess_list)), 2),
                "ess_per_1k_evals": round(float(np.mean(ess_per_1k)), 2),
                "rhat": round(float(rhat), 4),
                "accept_pct": round(float(np.mean(acc_rates)), 2),
                "div_pct": round(float(np.mean(div_rates)), 2),
                "abs_mean_err_q0": round(float(np.mean(mean_errs)), 4),
            }
            rows.append(row)
            chains_store[(target.name, sname)] = c0_list[0]

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.5), dpi=140)
    target_names = [t.name for t in targets]
    sampler_names = [s[0] for s in samplers]
    colors = ["#64748b", "#2563eb", "#16a34a"]
    x = np.arange(len(target_names))
    w = 0.25

    for idx, sname in enumerate(sampler_names):
        vals = [next(r["ess_per_1k_evals"] for r in rows if r["target"] == tn and r["sampler"] == sname) for tn in target_names]
        axes[0].bar(x + (idx - 1) * w, vals, width=w, label=sname, color=colors[idx])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Banana", "Centered\nFunnel", "Non-Centered\nFunnel"], fontsize=9)
    axes[0].set_ylabel("ESS / 1k Log-Prob & Grad Evals")
    axes[0].set_title("Compute-Normalized Efficiency (Higher Better)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    for idx, sname in enumerate(sampler_names):
        vals = [next(r["abs_mean_err_q0"] for r in rows if r["target"] == tn and r["sampler"] == sname) for tn in target_names]
        axes[1].bar(x + (idx - 1) * w, vals, width=w, label=sname, color=colors[idx])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Banana", "Centered\nFunnel", "Non-Centered\nFunnel"], fontsize=9)
    axes[1].set_ylabel("|E[q0] - 0| Bias")
    axes[1].set_title("Posterior Mean Error on q0 (Lower Better)")
    axes[1].grid(axis="y", alpha=0.3)

    for idx, sname in enumerate(sampler_names):
        c_cent = chains_store[("centered_funnel", sname)]
        c_nc = chains_store[("noncentered_funnel", sname)]
        axes[2].plot(c_cent[:250], alpha=0.75, lw=1.1, color=colors[idx], label=f"{sname} (centered)")
    axes[2].axhline(0.0, color="#111827", ls="--", lw=0.8)
    axes[2].set_xlabel("Draw Index (Post-Warmup)")
    axes[2].set_ylabel("Funnel Log-Scale y")
    axes[2].set_title("Centered Funnel Neck Exploration Trace")
    axes[2].legend(fontsize=8)
    axes[2].grid(alpha=0.3)

    fig.suptitle("MCMC Benchmark: RWMH vs HMC vs Dual-Averaging HMC", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "mcmc_funnel_bench.png")
    plt.close(fig)
    print("P01 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
