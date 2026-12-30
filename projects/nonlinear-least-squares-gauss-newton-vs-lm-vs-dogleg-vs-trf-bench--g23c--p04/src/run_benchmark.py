"""P04 V2 Benchmark: Discriminative Stress Tests (Far-Start Robustness, Box-Constrained Fitting, Wrapped Res Calls)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from nls_algos import make_exp_decay_data, make_rosenbrock_nls, run_solver_instrumented

os.makedirs("results", exist_ok=True)
solvers = [("Gauss-Newton", "gauss_newton"), ("LM (MINPACK)", "lm"), ("TRF", "trf"), ("Dogbox", "dogbox")]
metrics = {"far_start_success": {}, "bounded_err": {}, "rosenbrock_res_calls": {}}

# Panel A: Far-Start Convergence Success Rate on Exp Decay across perturbation radius R (15 seeds)
radii = [0.5, 1.5, 3.0, 5.0]
for sname, _ in solvers:
    metrics["far_start_success"][sname] = {}
for rad in radii:
    for sname, mkey in solvers:
        succ = 0
        for s in range(15):
            res, jac, th = make_exp_decay_data(n=80, noise=0.01, seed=100 + s)
            rng = np.random.default_rng(700 + s)
            x0 = th + rng.uniform(-rad, rad, size=3)
            out = run_solver_instrumented(mkey, res, x0, jac_fn=jac)
            if np.linalg.norm(out["x"] - th) < 0.15:
                succ += 1
        metrics["far_start_success"][sname][str(rad)] = succ / 15.0 * 100.0

# Panel B: Box-Constrained Exp Decay (high noise=0.35, true decay rate near boundary 0.15, bounds=[0.1, 0.1, 0.0]..[5, 3, 2])
# Unconstrained GN/LM can drift to negative decay rates, while TRF/Dogbox enforce physical bounds!
bounds = (np.array([0.1, 0.1, 0.0]), np.array([5.0, 3.0, 2.0]))
for sname, mkey in solvers:
    errs = []
    for s in range(15):
        rng = np.random.default_rng(800 + s)
        t = np.linspace(0.0, 3.0, 30)
        th = np.array([1.2, 0.15, 0.1])
        y = th[0] * np.exp(-th[1] * t) + th[2] + rng.normal(0.0, 0.35, size=len(t))
        res = lambda p, t=t, y=y: p[0] * np.exp(-np.clip(p[1], -5.0, 10.0) * t) + p[2] - y
        jac = lambda p, t=t: np.column_stack([np.exp(-np.clip(p[1], -5.0, 10.0) * t), -p[0] * t * np.exp(-np.clip(p[1], -5.0, 10.0) * t), np.ones_like(t)])
        x0 = np.array([1.0, 0.4, 0.3])
        out = run_solver_instrumented(mkey, res, x0, jac_fn=jac, bounds=bounds)
        errs.append(float(np.linalg.norm(out["x"] - th)))
    metrics["bounded_err"][sname] = {
        "med": float(np.median(errs)), "p25": float(np.percentile(errs, 25)), "p75": float(np.percentile(errs, 75))
    }

# Panel C: True Wrapped Residual Calls on High-Curvature Rosenbrock (scale=10, 15 far starts)
res_r, jac_r, th_r = make_rosenbrock_nls(scale=10.0)
for sname, mkey in solvers:
    calls = []
    for s in range(15):
        rng = np.random.default_rng(900 + s)
        x0 = np.array([rng.uniform(-2.0, -0.5), rng.uniform(-1.0, 2.0)])
        out = run_solver_instrumented(mkey, res_r, x0, jac_fn=jac_r, max_nfev=200)
        calls.append(out["res_calls"])
    metrics["rosenbrock_res_calls"][sname] = {
        "med": float(np.median(calls)), "p25": float(np.percentile(calls, 25)), "p75": float(np.percentile(calls, 75))
    }

with open("results/nls_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

colors = {"Gauss-Newton": "#64748b", "LM (MINPACK)": "#1d63dc", "TRF": "#16a34a", "Dogbox": "#ea580c"}
fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
fig.suptitle("Nonlinear Least Squares V2: Far-Start Robustness, Box Constraints & Wrapped Eval Cost (g23c P04, 15 Seeds)", fontsize=12.5, fontweight="bold")

# Panel A: Far-Start Success Rate
ax = axes[0]
for sname, _ in solvers:
    ys = [metrics["far_start_success"][sname][str(r)] for r in radii]
    ax.plot(radii, ys, "-o", color=colors[sname], lw=2.2, markersize=6, label=sname)
ax.set_xticks(radii)
ax.set_ylim(-5, 108)
ax.set_xlabel("Initial Perturbation Radius R (Exp Decay)")
ax.set_ylabel("Convergence Success Rate (%)")
ax.set_title("A. Far-Initialization Robustness", fontweight="bold")
ax.grid(True, alpha=0.25)

# Panel B: Box-Constrained Parameter Error (Linear scale, IQR)
ax = axes[1]
xs = np.arange(len(solvers))
meds = [metrics["bounded_err"][s]["med"] for s, _ in solvers]
lo = [max(0.0, metrics["bounded_err"][s]["med"] - metrics["bounded_err"][s]["p25"]) for s, _ in solvers]
hi = [max(0.0, metrics["bounded_err"][s]["p75"] - metrics["bounded_err"][s]["med"]) for s, _ in solvers]
ax.bar(xs, meds, yerr=[lo, hi], color=[colors[s] for s, _ in solvers], alpha=0.85, capsize=5, width=0.55)
ax.set_yscale("log")
ax.set_ylim(0.1, max(meds[i] + hi[i] for i in range(len(meds))) * 2.2)
for i, v in enumerate(meds):
    ax.text(i, v * 1.18, f"{v:.2f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
ax.set_xticks(xs); ax.set_xticklabels([s for s, _ in solvers], fontsize=8.8)
ax.set_ylabel("Parameter L2 Error (Log, Lower Better)")
ax.set_title("B. Noisy Boundary Fit (TRF/Dogbox Bounded)", fontweight="bold")
ax.grid(True, axis="y", alpha=0.25)

# Panel C: True Wrapped Residual Calls on Rosenbrock
ax = axes[2]
y_pos = np.arange(len(solvers))
meds_c = [metrics["rosenbrock_res_calls"][s]["med"] for s, _ in solvers]
lo_c = [max(0.0, metrics["rosenbrock_res_calls"][s]["med"] - metrics["rosenbrock_res_calls"][s]["p25"]) for s, _ in solvers]
hi_c = [max(0.0, metrics["rosenbrock_res_calls"][s]["p75"] - metrics["rosenbrock_res_calls"][s]["med"]) for s, _ in solvers]
ax.barh(y_pos, meds_c, xerr=[lo_c, hi_c], color=[colors[s] for s, _ in solvers], alpha=0.85, capsize=4, height=0.52)
for i, v in enumerate(meds_c):
    ax.text(v + hi_c[i] + 1.5, i, f"{v:.0f} calls", va="center", fontsize=8.8, fontweight="bold")
ax.set_yticks(y_pos); ax.set_yticklabels([s for s, _ in solvers], fontsize=9)
ax.set_xlim(0, max(meds_c) * 1.35)
ax.set_xlabel("Wrapped Residual Evaluations (Rosenbrock, Median+IQR)")
ax.set_title("C. True Residual Call Cost (Symmetric Counter)", fontweight="bold")
ax.grid(True, axis="x", alpha=0.25)

handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.005), frameon=True, fontsize=9.5)
plt.tight_layout(rect=[0, 0.08, 1, 0.94])
plt.savefig("results/nls_benchmark.png")
print("P04 V2 done.")
