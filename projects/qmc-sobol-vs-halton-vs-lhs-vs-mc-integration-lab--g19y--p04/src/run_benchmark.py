"""Run P04 Quasi-Monte Carlo vs Monte Carlo integration benchmark (single-threaded)."""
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
    y = np.log(np.asarray(errs, dtype=np.float64))
    res = stats.linregress(x, y)
    t_crit = float(stats.t.ppf(0.975, df=len(ns) - 2))
    return {
        "alpha": round(float(-res.slope), 3),
        "ci95": round(t_crit * float(res.stderr), 3),
        "r2": round(float(res.rvalue ** 2), 4),
    }


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [64, 128, 256, 512, 1024, 2048]
    reps = 16
    methods = ["PRNG MC", "Latin Hypercube", "Halton (Scrambled)", "Sobol (Owen)"]
    tasks = [
        ("smooth_prod_d5", 5, "A. Smooth Product (d=5)"),
        ("genz_corner_d10", 10, "B. Smooth Exponential (d=10)"),
        ("discontinuous_d5", 5, "C. Discontinuous Indicator (d=5)"),
    ]

    summary = {}
    gen_ms = {m: [] for m in methods}

    for task_name, d, _ in tasks:
        summary[task_name] = {"d": d, "rmse": {}, "rate": {}, "wilcoxon_p_n2048": {}}
        abs_err_2048 = {}
        for m in methods:
            rmses = []
            for n in ns:
                errs = []
                for r in range(reps):
                    seed = 1904 + r * 97 + n
                    t0 = time.perf_counter()
                    X = sample_points(m, n, d, seed)
                    if task_name == "smooth_prod_d5" and n == 2048:
                        gen_ms[m].append((time.perf_counter() - t0) * 1000.0)
                    vals, exact = eval_integrand(task_name, X)
                    errs.append(float(np.mean(vals)) - exact)
                rmses.append(float(np.sqrt(np.mean(np.square(errs)))))
                if n == 2048:
                    abs_err_2048[m] = np.abs(errs)
            summary[task_name]["rmse"][m] = rmses
            summary[task_name]["rate"][m] = rate_fit(ns, rmses)
        for m in methods:
            if m == "PRNG MC":
                continue
            stat = stats.wilcoxon(abs_err_2048[m], abs_err_2048["PRNG MC"], alternative="less")
            summary[task_name]["wilcoxon_p_n2048"][m] = round(float(stat.pvalue), 5)

    payload = {
        "ns": ns,
        "reps": reps,
        "tasks": summary,
        "gen_ms_n2048_d5": {m: round(float(np.median(gen_ms[m])), 3) for m in methods},
    }
    (out_dir / "qmc_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    colors = {"PRNG MC": "#7f7f7f", "Latin Hypercube": "#ff7f0e", "Halton (Scrambled)": "#2ca02c", "Sobol (Owen)": "#1f77b4"}
    markers = {"PRNG MC": "o", "Latin Hypercube": "s", "Halton (Scrambled)": "^", "Sobol (Owen)": "D"}

    for ax, (task_name, _, title) in zip(axes, tasks):
        for m in methods:
            rt = summary[task_name]["rate"][m]
            ax.loglog(ns, summary[task_name]["rmse"][m], marker=markers[m], color=colors[m], lw=2.0, ms=5.5,
                      label=f"{m} (α={rt['alpha']:.2f}±{rt['ci95']:.2f})")
        # O(N^-0.5) and O(N^-1.0) reference guides anchored at N=64
        ref0 = summary[task_name]["rmse"]["PRNG MC"][0]
        ax.loglog(ns, [ref0 * (n / ns[0]) ** (-0.5) for n in ns], ":", color="#444444", lw=1.2, label="O(N⁻⁰·⁵)")
        ax.loglog(ns, [ref0 * (n / ns[0]) ** (-1.0) for n in ns], "--", color="#444444", lw=1.1, label="O(N⁻¹·⁰)")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Sample Size N")
        ax.set_ylabel("Integration RMSE (16 reps)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(loc="lower left", fontsize=7.5, frameon=True)

    fig.suptitle("Quasi-Monte Carlo vs Monte Carlo Integration Convergence (Batch g19y P04)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.02, 1.0, 0.94])
    fig.savefig(out_dir / "qmc_benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 benchmark complete.")


if __name__ == "__main__":
    main()
