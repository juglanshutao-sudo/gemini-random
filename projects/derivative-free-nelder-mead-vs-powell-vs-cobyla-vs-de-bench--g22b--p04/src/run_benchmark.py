"""Run P04 DFO V2 benchmark (true noiseless eval on noisy sphere + all 3 landscapes fev)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dfo_bench import rosenbrock, rastrigin, sphere_true, sphere_noisy, run_dfo_solver

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {
        "med": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "succ_1e4_pct": float(100.0 * np.mean(a <= 1e-4)),
    }

def main():
    os.makedirs("results", exist_ok=True)
    methods = ["Nelder-Mead", "Powell", "COBYLA", "Diff-Evol"]
    seeds = list(range(10))
    budget = 2500

    problems = [
        ("rosenbrock_4d", "Rosenbrock (4D)", 4, lambda s: (rosenbrock, rosenbrock)),
        ("rastrigin_4d", "Rastrigin (4D)", 4, lambda s: (rastrigin, rastrigin)),
        ("noisy_sphere_4d", "Noisy Sphere (4D, σ=1e-3)", 4, lambda s: (lambda x, r=np.random.default_rng(7000 + s): sphere_noisy(x, 1e-3, r), sphere_true)),
    ]

    prob_res = {pk: {m: {"fun": [], "fev": []} for m in methods} for pk, _, _, _ in problems}
    for pk, _, d, factory in problems:
        for s in seeds:
            for m in methods:
                fn, tfn = factory(s)
                out = run_dfo_solver(m, fn, tfn, d, budget, seed=100 + s, multistart=(pk == "rastrigin_4d"))
                prob_res[pk][m]["fun"].append(max(out["true_fun"], 1e-12))
                prob_res[pk][m]["fev"].append(out["fev"])

    dims = [2, 4, 6, 8]
    dim_res = {m: {"med": [], "p25": [], "p75": []} for m in methods}
    for d in dims:
        vals = {m: [] for m in methods}
        for s in range(8):
            for m in methods:
                out = run_dfo_solver(m, rosenbrock, rosenbrock, d, 3000, seed=500 + d + s, multistart=False)
                vals[m].append(max(out["true_fun"], 1e-12))
        for m in methods:
            q = qstats(vals[m])
            for k in ("med", "p25", "p75"):
                dim_res[m][k].append(q[k])

    metrics = {
        "seeds": len(seeds), "budget_panel_a": budget, "budget_panel_b": 3000,
        "prob_res": {pk: {m: {"true_fun": qstats(prob_res[pk][m]["fun"]), "fev": qstats(prob_res[pk][m]["fev"])} for m in methods} for pk, _, _, _ in problems},
        "dims": dims, "dim_res": dim_res,
    }
    with open("results/dfo_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    colors = {"Nelder-Mead": "#2563eb", "Powell": "#16a34a", "COBYLA": "#64748b", "Diff-Evol": "#ea580c"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Derivative-Free Optimization V2: True Noiseless Evaluation & Multi-Start Rastrigin (g22b P04)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    ax.axhline(1e-12, color="#94a3b8", ls=":", lw=1.0, label="Plot floor (≤1e-12)")
    offs = np.linspace(-0.28, 0.28, len(methods))
    for i, m in enumerate(methods):
        xs = np.arange(len(problems)) + offs[i]
        meds = [metrics["prob_res"][pk][m]["true_fun"]["med"] for pk, _, _, _ in problems]
        lo = [meds[j] - metrics["prob_res"][problems[j][0]][m]["true_fun"]["p25"] for j in range(len(problems))]
        hi = [metrics["prob_res"][problems[j][0]][m]["true_fun"]["p75"] - meds[j] for j in range(len(problems))]
        ax.errorbar(xs, meds, yerr=[lo, hi], fmt="o", ms=6, capsize=3, color=colors[m], label=m)
    ax.set_yscale("log")
    ax.set_xticks(range(len(problems)))
    ax.set_xticklabels([p[1] for p in problems], fontsize=8)
    ax.set_ylabel("True Noiseless Gap (Log, Median + IQR)")
    ax.set_title("A. 4D Accuracy (budget=2500 fev, 10 seeds)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1]
    for m in methods:
        ax.plot(dims, dim_res[m]["med"], "-s", lw=2, ms=5, color=colors[m], label=m)
        ax.fill_between(dims, dim_res[m]["p25"], dim_res[m]["p75"], color=colors[m], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(dims)
    ax.set_xlabel("Dimension d (Rosenbrock, 3000 fev, 8 seeds)")
    ax.set_ylabel("Final Rosenbrock Value (Log, IQR)")
    ax.set_title("B. Dimension Scaling (Single-Start)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[2]
    ax.axvline(budget, color="#dc2626", ls="--", lw=1.2, label="Budget Cap (2500 fev)")
    y_offs = np.linspace(-0.22, 0.22, len(problems))
    markers = ["o", "^", "D"]
    for j, (pk, plabel, _, _) in enumerate(problems):
        for i, m in enumerate(methods):
            st = metrics["prob_res"][pk][m]["fev"]
            ax.errorbar(st["med"], i + y_offs[j], xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]],
                        fmt=markers[j], ms=5.5, capsize=2.5, color=colors[m], label=plabel if i == 0 else None)
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels(methods, fontsize=8.5)
    ax.set_xlabel("Function Evaluations Used (Median + IQR)")
    ax.set_xlim(0, 2900)
    ax.set_title("C. Budget Usage Across All 3 Landscapes", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, axis="x")

    handles, labels = [], []
    seen = set()
    for ax_i in axes:
        for h, l in zip(*ax_i.get_legend_handles_labels()):
            if l not in seen:
                seen.add(l)
                handles.append(h); labels.append(l)
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8, frameon=True, bbox_to_anchor=(0.5, -0.06))
    plt.tight_layout(rect=[0, 0.09, 1, 0.94])
    plt.savefig("results/dfo_benchmark.png", dpi=160, bbox_inches="tight")
    print("P04 V2 benchmark done.")

if __name__ == "__main__":
    main()
