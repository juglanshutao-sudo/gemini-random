"""Run P04 Nonlinear Least Squares V1 benchmark."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from nls_algos import make_exp_decay_data, make_gaussian_peak_data, run_gauss_newton, run_scipy_nls

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    methods = ["Gauss-Newton", "LM (MINPACK)", "TRF", "Dogbox"]
    noises = [0.005, 0.02, 0.06, 0.15]
    rmse_exp = {m: {str(ns): [] for ns in noises} for m in methods}
    nfev_exp = {m: [] for m in methods}
    rmse_peak = {m: [] for m in methods}

    for ns in noises:
        for s in range(10):
            res, jac, th = make_exp_decay_data(100 + s, noise=ns)
            x0 = th + np.random.default_rng(500 + s).uniform(-0.8, 0.8, size=len(th))
            x0[1] = max(0.2, x0[1])
            for m, fn in [
                ("Gauss-Newton", lambda: run_gauss_newton(res, jac, x0)),
                ("LM (MINPACK)", lambda: run_scipy_nls("lm", res, jac, x0)),
                ("TRF", lambda: run_scipy_nls("trf", res, jac, x0)),
                ("Dogbox", lambda: run_scipy_nls("dogbox", res, jac, x0)),
            ]:
                out = fn()
                rmse_exp[m][str(ns)].append(float(np.linalg.norm(out["x"] - th)))
                if ns == 0.02:
                    nfev_exp[m].append(out["nfev"])

    for s in range(10):
        res, jac, th = make_gaussian_peak_data(200 + s, noise=0.03)
        x0 = th + np.random.default_rng(800 + s).uniform(-0.25, 0.25, size=len(th))
        for m, fn in [
            ("Gauss-Newton", lambda: run_gauss_newton(res, jac, x0)),
            ("LM (MINPACK)", lambda: run_scipy_nls("lm", res, jac, x0)),
            ("TRF", lambda: run_scipy_nls("trf", res, jac, x0)),
            ("Dogbox", lambda: run_scipy_nls("dogbox", res, jac, x0)),
        ]:
            out = fn()
            rmse_peak[m].append(float(np.linalg.norm(out["x"] - th)))

    metrics = {
        "noises": noises, "seeds": 10,
        "rmse_exp": {m: {str(ns): qstats(rmse_exp[m][str(ns)]) for ns in noises} for m in methods},
        "nfev_exp_002": {m: qstats(nfev_exp[m]) for m in methods},
        "rmse_peak": {m: qstats(rmse_peak[m]) for m in methods},
    }
    json.dump(metrics, open("results/nls_metrics.json", "w"), indent=2)

    colors = {"Gauss-Newton": "#64748b", "LM (MINPACK)": "#2563eb", "TRF": "#16a34a", "Dogbox": "#ea580c"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Nonlinear Least Squares: Gauss-Newton vs LM vs TRF vs Dogbox (g23c P04)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    for m in methods:
        meds = [metrics["rmse_exp"][m][str(ns)]["med"] for ns in noises]
        ax.plot(noises, meds, "-o", lw=2, ms=5, color=colors[m], label=m)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Observation Noise σ (Exp Decay, 10 seeds)")
    ax.set_ylabel("Parameter Error ||θ - θ*||2 (Log)")
    ax.set_title("A. Noise Scaling on Exp Decay", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1]
    for i, m in enumerate(methods):
        st = metrics["rmse_peak"][m]
        ax.errorbar(i, st["med"], yerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="o", ms=7, capsize=4, color=colors[m])
    ax.set_yscale("log")
    ax.set_xticks(range(len(methods)))
    ax.set_xticklabels(methods, fontsize=8)
    ax.set_ylabel("6-Param Peak Mixture Error (Log)")
    ax.set_title("B. Double-Gaussian Mixture (σ=0.03)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[2]
    for i, m in enumerate(methods):
        st = metrics["nfev_exp_002"][m]
        ax.errorbar(st["med"], i, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="D", ms=7, capsize=4, color=colors[m])
        ax.text(st["p75"] + 1.5, i, f"{st['med']:.1f} fev", va="center", fontsize=8, fontweight="bold")
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels(methods, fontsize=8.5)
    ax.set_xlim(0, max(metrics["nfev_exp_002"][m]["p75"] for m in methods) + 15)
    ax.set_xlabel("Residual Evaluations (Exp Decay σ=0.02)")
    ax.set_title("C. Evaluation Efficiency", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, axis="x")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, -0.05))
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig("results/nls_benchmark.png", dpi=160, bbox_inches="tight")
    print("P04 V1 done.")

if __name__ == "__main__":
    main()
