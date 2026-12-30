"""Run P04 QMC vs MC benchmark (V2 — reps=32, SeedSequence, Mann-Whitney U + Holm, clean bottom legend)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from qmc_lab import eval_integrand, sample_points


def rate_fit(ns: list[int], errs: list[float]) -> dict:
    x = np.log(np.asarray(ns, dtype=np.float64))
    y = np.log(np.maximum(np.asarray(errs, dtype=np.float64), 1e-15))
    res = stats.linregress(x, y)
    t_crit = float(stats.t.ppf(0.975, df=len(ns) - 2))
    return {
        "alpha": round(float(-res.slope), 3),
        "ci95": round(t_crit * float(res.stderr), 3),
        "r2": round(float(res.rvalue ** 2), 4),
        "intercept": float(res.intercept),
    }


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [64, 128, 256, 512, 1024, 2048]
    reps = 32
    methods = ["PRNG MC", "Latin Hypercube", "Halton (Scrambled)", "Sobol (Owen)"]
    tasks = [
        ("smooth_prod_d5", 5, "A. Smooth Product (d=5)"),
        ("genz_corner_d10", 10, "B. Genz Corner Exponential (d=10)"),
        ("discontinuous_d5", 5, "C. Discontinuous Indicator (d=5)"),
    ]

    summary = {}
    gen_ms = {m: [] for m in methods}
    raw_pvals = []

    for t_idx, (task_name, d, _) in enumerate(tasks):
        summary[task_name] = {"d": d, "rmse": {}, "rmse_p25": {}, "rmse_p75": {}, "rate": {}, "mwu_p_n2048": {}}
        abs_err_2048 = {}
        for m in methods:
            rmses, p25s, p75s = [], [], []
            for n in ns:
                errs = []
                for r in range(reps):
                    ss = np.random.SeedSequence([1904, t_idx, n, r])
                    t0 = time.perf_counter()
                    X = sample_points(m, n, d, ss)
                    if task_name == "smooth_prod_d5" and n == 2048:
                        gen_ms[m].append((time.perf_counter() - t0) * 1000.0)
                    vals, exact = eval_integrand(task_name, X)
                    errs.append(float(np.mean(vals)) - exact)
                abs_e = np.abs(errs)
                rmses.append(float(np.sqrt(np.mean(np.square(errs)))))
                p25s.append(float(np.percentile(abs_e, 25)))
                p75s.append(float(np.percentile(abs_e, 75)))
                if n == 2048:
                    abs_err_2048[m] = abs_e
            summary[task_name]["rmse"][m] = rmses
            summary[task_name]["rmse_p25"][m] = p25s
            summary[task_name]["rmse_p75"][m] = p75s
            summary[task_name]["rate"][m] = rate_fit(ns, rmses)
        for m in methods:
            if m == "PRNG MC":
                continue
            stat = stats.mannwhitneyu(abs_err_2048[m], abs_err_2048["PRNG MC"], alternative="less")
            p = float(stat.pvalue)
            raw_pvals.append((task_name, m, p))

    # Holm-Bonferroni correction across all 9 tests
    raw_pvals.sort(key=lambda x: x[2])
    m_tests = len(raw_pvals)
    running_max = 0.0
    for idx, (task_name, m, p) in enumerate(raw_pvals):
        adj = min(1.0, p * (m_tests - idx))
        running_max = max(running_max, adj)
        summary[task_name]["mwu_p_n2048"][m] = round(running_max, 5)

    payload = {
        "ns": ns,
        "reps": reps,
        "tasks": summary,
        "gen_ms_n2048_d5": {m: round(float(np.median(gen_ms[m])), 3) for m in methods},
    }
    (out_dir / "qmc_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 3-panel V2 plot (shared bottom legend, OLS-anchored reference lines, clean annotations)
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    colors = {"PRNG MC": "#7f7f7f", "Latin Hypercube": "#ff7f0e", "Halton (Scrambled)": "#2ca02c", "Sobol (Owen)": "#1f77b4"}
    markers = {"PRNG MC": "o", "Latin Hypercube": "s", "Halton (Scrambled)": "^", "Sobol (Owen)": "D"}

    for ax, (task_name, _, title) in zip(axes, tasks):
        for m in methods:
            ax.loglog(ns, summary[task_name]["rmse"][m], marker=markers[m], color=colors[m], lw=2.0, ms=5.5, label=m)
        # OLS-anchored O(N^-0.5) and O(N^-1.0) guides
        mc_int = summary[task_name]["rate"]["PRNG MC"]["intercept"]
        ref_base = float(np.exp(mc_int) * (ns[0] ** (-0.5)))
        ax.loglog(ns, [ref_base * (n / ns[0]) ** (-0.5) for n in ns], ":", color="#444444", lw=1.2, label="O(N⁻⁰·⁵)")
        ax.loglog(ns, [ref_base * (n / ns[0]) ** (-1.0) for n in ns], "--", color="#444444", lw=1.1, label="O(N⁻¹·⁰)")
        # Compact rate + Holm-p callout box in upper right
        r_mc = summary[task_name]["rate"]["PRNG MC"]["alpha"]
        r_hal = summary[task_name]["rate"]["Halton (Scrambled)"]["alpha"]
        r_sob = summary[task_name]["rate"]["Sobol (Owen)"]["alpha"]
        p_sob = summary[task_name]["mwu_p_n2048"]["Sobol (Owen)"]
        txt = f"α: MC={r_mc:.2f} | Hal={r_hal:.2f} | Sob={r_sob:.2f}\nSobol vs MC Holm p={p_sob:.4g}"
        ax.text(0.04, 0.05, txt, transform=ax.transAxes, fontsize=7.8,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#cccccc", alpha=0.92))
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Sample Size N")
        ax.set_ylabel("Integration RMSE (32 reps)")
        ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Quasi-Monte Carlo vs Monte Carlo Integration Convergence (Batch g19y P04 V2)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.09, 1.0, 0.94])
    fig.savefig(out_dir / "qmc_benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    main()
