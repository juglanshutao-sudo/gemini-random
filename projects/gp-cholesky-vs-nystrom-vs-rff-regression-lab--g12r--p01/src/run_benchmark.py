"""Run GP Scaling Benchmark (Exact Cholesky vs Nystrom vs RFF vs Local kNN-GP) and plot 3-panel figure."""
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gp_solvers import (
    exact_gp_predict,
    nystrom_gp_predict,
    rff_gp_predict,
    local_knn_gp_predict,
    gaussian_nll,
    make_gp_dataset,
)

OUT_DIR = Path(__file__).resolve().parent.parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def med_iqr(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {
        "median": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
    }


def main():
    seeds = list(range(5))
    # Warmup
    Xw, yw, Xtw, _, nw = make_gp_dataset("friedman_5d", 120, 40, seed=99)
    exact_gp_predict(Xw, yw, Xtw, lengthscale=0.8, noise_var=nw)
    nystrom_gp_predict(Xw, yw, Xtw, n_inducing=32, lengthscale=0.8, noise_var=nw)
    rff_gp_predict(Xw, yw, Xtw, n_features=64, lengthscale=0.8, noise_var=nw)

    # Panel 1: Runtime Scaling on 5D Friedman (N=150..1200)
    ns = [150, 300, 600, 900, 1200]
    scaling = []
    for n in ns:
        rec = {"n": n}
        for name in ("ExactGP", "Nystrom(M=96)", "RFF(D=192)", "LocalKNN(k=40)"):
            times = []
            for s in seeds:
                X_tr, y_tr, X_te, _, nvar = make_gp_dataset("friedman_5d", n, 150, seed=s)
                t0 = time.perf_counter()
                if name == "ExactGP":
                    exact_gp_predict(X_tr, y_tr, X_te, lengthscale=0.8, noise_var=nvar)
                elif name == "Nystrom(M=96)":
                    nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=96, lengthscale=0.8, noise_var=nvar, seed=s)
                elif name == "RFF(D=192)":
                    rff_gp_predict(X_tr, y_tr, X_te, n_features=192, lengthscale=0.8, noise_var=nvar, seed=s)
                else:
                    local_knn_gp_predict(X_tr, y_tr, X_te, k=40, lengthscale=0.8, noise_var=nvar)
                times.append((time.perf_counter() - t0) * 1000.0)
            rec[name] = med_iqr(times)
        scaling.append(rec)

    # Panel 2: Basis Size Sweep (M / D = 16..256) at N=800 on 5D Friedman (RMSE)
    ranks = [16, 32, 64, 128, 256]
    basis_sweep = {"ranks": ranks, "Nystrom": [], "RFF": [], "ExactGP": None}
    exact_rmses = []
    for s in seeds:
        X_tr, y_tr, X_te, y_te, nvar = make_gp_dataset("friedman_5d", 800, 200, seed=s)
        m_ex, _ = exact_gp_predict(X_tr, y_tr, X_te, lengthscale=0.8, noise_var=nvar)
        exact_rmses.append(float(np.sqrt(np.mean((m_ex - y_te) ** 2))))
    basis_sweep["ExactGP"] = med_iqr(exact_rmses)

    for r in ranks:
        nys_r, rff_r = [], []
        for s in seeds:
            X_tr, y_tr, X_te, y_te, nvar = make_gp_dataset("friedman_5d", 800, 200, seed=s)
            m_n, _ = nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=r, lengthscale=0.8, noise_var=nvar, seed=s)
            m_r, _ = rff_gp_predict(X_tr, y_tr, X_te, n_features=r, lengthscale=0.8, noise_var=nvar, seed=s)
            nys_r.append(float(np.sqrt(np.mean((m_n - y_te) ** 2))))
            rff_r.append(float(np.sqrt(np.mean((m_r - y_te) ** 2))))
        basis_sweep["Nystrom"].append(med_iqr(nys_r))
        basis_sweep["RFF"].append(med_iqr(rff_r))

    # Panel 3: RMSE & NLL on 5D Friedman (N=800) across all 4 methods
    summary_5d = {}
    for name in ("ExactGP", "Nystrom(M=96)", "RFF(D=192)", "LocalKNN(k=40)"):
        rmses, nlls = [], []
        for s in seeds:
            X_tr, y_tr, X_te, y_te, nvar = make_gp_dataset("friedman_5d", 800, 200, seed=s)
            if name == "ExactGP":
                m, v = exact_gp_predict(X_tr, y_tr, X_te, lengthscale=0.8, noise_var=nvar)
            elif name == "Nystrom(M=96)":
                m, v = nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=96, lengthscale=0.8, noise_var=nvar, seed=s)
            elif name == "RFF(D=192)":
                m, v = rff_gp_predict(X_tr, y_tr, X_te, n_features=192, lengthscale=0.8, noise_var=nvar, seed=s)
            else:
                m, v = local_knn_gp_predict(X_tr, y_tr, X_te, k=40, lengthscale=0.8, noise_var=nvar)
            rmses.append(float(np.sqrt(np.mean((m - y_te) ** 2))))
            nlls.append(gaussian_nll(y_te, m, v))
        summary_5d[name] = {"rmse": med_iqr(rmses), "nll": med_iqr(nlls)}

    metrics = {"scaling": scaling, "basis_sweep": basis_sweep, "summary_5d": summary_5d}
    (OUT_DIR / "gp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot 3-panel publication-grade chart
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    styles = {
        "ExactGP": ("#d62728", "o", "-"),
        "Nystrom(M=96)": ("#1f77b4", "s", "-"),
        "RFF(D=192)": ("#2ca02c", "^", "--"),
        "LocalKNN(k=40)": ("#ff7f0e", "D", "-."),
    }

    # Panel 1: Runtime Scaling
    ax = axes[0]
    for name, (col, mk, ls) in styles.items():
        meds = [r[name]["median"] for r in scaling]
        p25 = [r[name]["p25"] for r in scaling]
        p75 = [r[name]["p75"] for r in scaling]
        ax.plot(ns, meds, marker=mk, linestyle=ls, color=col, lw=2, label=name)
        ax.fill_between(ns, p25, p75, color=col, alpha=0.15)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("Training Size N (Friedman 5D)")
    ax.set_ylabel("Wall Time (ms, median & IQR)")
    ax.set_title("Runtime Scaling: O(N^3) vs O(NM^2) vs O(ND^2)")
    ax.grid(True, alpha=0.3)

    # Panel 2: Basis Size Convergence
    ax = axes[1]
    ex_med = basis_sweep["ExactGP"]["median"]
    ax.axhline(ex_med, color="#d62728", ls=":", lw=2, label=f"ExactGP ({ex_med:.3f})")
    for key, col, mk in [("Nystrom", "#1f77b4", "s"), ("RFF", "#2ca02c", "^")]:
        meds = [r["median"] for r in basis_sweep[key]]
        p25 = [r["p25"] for r in basis_sweep[key]]
        p75 = [r["p75"] for r in basis_sweep[key]]
        ax.plot(ranks, meds, marker=mk, color=col, lw=2, label=key)
        ax.fill_between(ranks, p25, p75, color=col, alpha=0.15)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ranks)
    ax.set_xticklabels([str(x) for x in ranks])
    ax.set_xlabel("Basis Size (Inducing M / Features D)")
    ax.set_ylabel("Test RMSE (median & IQR)")
    ax.set_title("Approximation Accuracy vs Basis Size (N=800)")
    ax.legend(fontsize=8.5, loc="upper right")
    ax.grid(True, alpha=0.3)

    # Panel 3: RMSE vs NLL Calibration (N=800)
    ax = axes[2]
    names = list(styles.keys())
    x = np.arange(len(names))
    rmses = [summary_5d[k]["rmse"]["median"] for k in names]
    nlls = [summary_5d[k]["nll"]["median"] for k in names]
    w = 0.36
    ax.bar(x - w / 2, rmses, width=w, color="#3b82f6", label="Test RMSE (lower better)")
    ax.bar(x + w / 2, nlls, width=w, color="#f59e0b", label="Gaussian NLL (lower better)")
    for i, (rv, nv) in enumerate(zip(rmses, nlls)):
        ax.text(i - w / 2, rv + 0.015, f"{rv:.3f}", ha="center", va="bottom", fontsize=7.5)
        ax.text(i + w / 2, nv + 0.015, f"{nv:.2f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(["ExactGP", "Nystrom\n(M=96)", "RFF\n(D=192)", "LocalKNN\n(k=40)"], fontsize=8.5)
    ax.set_ylabel("Error / Negative Log-Likelihood")
    ax.set_title("Accuracy & Uncertainty Calibration (N=800)")
    ax.set_ylim(min(0.0, min(nlls) - 0.15), max(max(rmses), max(nlls)) * 1.25)
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, axis="y", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), fontsize=9.5)
    fig.suptitle("Gaussian Process Scaling Lab: Exact Cholesky vs Nystrom vs RFF vs Local kNN-GP (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT_DIR / "gp_benchmark.png")
    plt.close(fig)
    print(
        f"P01 complete: N=1200 ExactGP={scaling[-1]['ExactGP']['median']:.2f}ms "
        f"Nystrom={scaling[-1]['Nystrom(M=96)']['median']:.2f}ms "
        f"RFF={scaling[-1]['RFF(D=192)']['median']:.2f}ms"
    )


if __name__ == "__main__":
    main()
