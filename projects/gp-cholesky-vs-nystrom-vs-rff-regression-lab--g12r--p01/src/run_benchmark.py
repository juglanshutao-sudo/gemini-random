"""V2 Benchmark for P01: Exact Cholesky GP vs Nystrom vs RFF vs Local KNN."""
from __future__ import annotations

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
    make_friedman_5d,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def _iqr_stats(arr: list[float]) -> dict:
    a = np.asarray(arr, dtype=np.float64)
    return {
        "median": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "mean": float(np.mean(a)),
        "sd": float(np.std(a)),
    }


def main() -> None:
    seeds = list(range(8))
    noise = 0.2
    nvar = noise * noise
    ls = 0.8

    # Warmup all 4 solvers
    Xw, yw, Xtw, _, _ = make_friedman_5d(120, 40, noise, 99)
    exact_gp_predict(Xw, yw, Xtw, ls, 1.0, nvar)
    nystrom_gp_predict(Xw, yw, Xtw, 48, ls, 1.0, nvar, seed=0)
    rff_gp_predict(Xw, yw, Xtw, 48, ls, 1.0, nvar, seed=0)
    local_knn_gp_predict(Xw, yw, Xtw, 32, ls, 1.0, nvar)

    # Panel 1: Scaling vs N with EQUAL basis rank (M = D = 96)
    ns = [200, 400, 800, 1400, 2400]
    scaling = []
    for n in ns:
        t_ex, t_ny, t_rf, t_kn = [], [], [], []
        for s in seeds:
            X_tr, y_tr, X_te, _, _ = make_friedman_5d(n, 200, noise, s)
            t0 = time.perf_counter()
            exact_gp_predict(X_tr, y_tr, X_te, ls, 1.0, nvar)
            t_ex.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            nystrom_gp_predict(X_tr, y_tr, X_te, 96, ls, 1.0, nvar, seed=s)
            t_ny.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            rff_gp_predict(X_tr, y_tr, X_te, 96, ls, 1.0, nvar, seed=s)
            t_rf.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            local_knn_gp_predict(X_tr, y_tr, X_te, 40, ls, 1.0, nvar)
            t_kn.append((time.perf_counter() - t0) * 1000.0)

        scaling.append({
            "N": n,
            "ExactGP_ms": _iqr_stats(t_ex),
            "Nystrom_ms": _iqr_stats(t_ny),
            "RFF_ms": _iqr_stats(t_rf),
            "LocalKNN_ms": _iqr_stats(t_kn),
        })

    # Panel 2: Accuracy vs Basis Size M=D at N=1000
    ranks = [16, 32, 64, 96, 128, 192, 256]
    rank_sweep = []
    exact_ref_rmse = []
    knn_ref_rmse = []
    for s in seeds:
        X_tr, y_tr, X_te, y_lat, _ = make_friedman_5d(1000, 250, noise, s)
        m_ex, _ = exact_gp_predict(X_tr, y_tr, X_te, ls, 1.0, nvar)
        exact_ref_rmse.append(float(np.sqrt(np.mean((m_ex - y_lat) ** 2))))
        m_kn, _ = local_knn_gp_predict(X_tr, y_tr, X_te, 40, ls, 1.0, nvar)
        knn_ref_rmse.append(float(np.sqrt(np.mean((m_kn - y_lat) ** 2))))

    for r in ranks:
        ny_r, rf_r = [], []
        for s in seeds:
            X_tr, y_tr, X_te, y_lat, _ = make_friedman_5d(1000, 250, noise, s)
            m_ny, _ = nystrom_gp_predict(X_tr, y_tr, X_te, r, ls, 1.0, nvar, seed=s)
            m_rf, _ = rff_gp_predict(X_tr, y_tr, X_te, r, ls, 1.0, nvar, seed=s)
            ny_r.append(float(np.sqrt(np.mean((m_ny - y_lat) ** 2))))
            rf_r.append(float(np.sqrt(np.mean((m_rf - y_lat) ** 2))))
        rank_sweep.append({
            "rank": r,
            "Nystrom_rmse": _iqr_stats(ny_r),
            "RFF_rmse": _iqr_stats(rf_r),
        })

    # Panels 3 & 4: Latent RMSE & Noisy-Target Gaussian NLL at N=1000 (equal rank M=D=96)
    cal = {k: {"rmse": [], "nll": []} for k in ("ExactGP", "Nystrom(M=96)", "RFF(D=96)", "LocalKNN(k=40)")}
    for s in seeds:
        X_tr, y_tr, X_te, y_lat, y_noisy = make_friedman_5d(1000, 250, noise, s)
        preds = {
            "ExactGP": exact_gp_predict(X_tr, y_tr, X_te, ls, 1.0, nvar),
            "Nystrom(M=96)": nystrom_gp_predict(X_tr, y_tr, X_te, 96, ls, 1.0, nvar, seed=s),
            "RFF(D=96)": rff_gp_predict(X_tr, y_tr, X_te, 96, ls, 1.0, nvar, seed=s),
            "LocalKNN(k=40)": local_knn_gp_predict(X_tr, y_tr, X_te, 40, ls, 1.0, nvar),
        }
        for name, (m, v) in preds.items():
            cal[name]["rmse"].append(float(np.sqrt(np.mean((m - y_lat) ** 2))))
            cal[name]["nll"].append(gaussian_nll(y_noisy, m, v))

    cal_summary = {
        name: {"rmse": _iqr_stats(d["rmse"]), "nll": _iqr_stats(d["nll"])}
        for name, d in cal.items()
    }

    payload = {
        "metadata": {
            "n_seeds": len(seeds),
            "seeds": seeds,
            "dataset": "Friedman-5D (standardized)",
            "hyperparameters": {"kernel": "rbf", "lengthscale": ls, "variance": 1.0, "noise_var": nvar, "fixed_shared": True},
            "equal_basis_rank": 96,
        },
        "scaling": scaling,
        "rank_sweep": rank_sweep,
        "exact_ref_rmse": _iqr_stats(exact_ref_rmse),
        "knn_ref_rmse": _iqr_stats(knn_ref_rmse),
        "calibration_N1000": cal_summary,
    }
    (RESULTS_DIR / "gp_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 2x2 figure — zero legend collisions, separate RMSE and NLL panels
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    colors = {
        "ExactGP": "#1f77b4",
        "Nystrom(M=96)": "#2ca02c",
        "RFF(D=96)": "#d62728",
        "LocalKNN(k=40)": "#9467bd",
    }

    # Panel 1: Runtime Scaling
    ax = axes[0, 0]
    nv = np.array([r["N"] for r in scaling], dtype=float)
    for label, key in [
        ("ExactGP", "ExactGP_ms"),
        ("Nystrom(M=96)", "Nystrom_ms"),
        ("RFF(D=96)", "RFF_ms"),
        ("LocalKNN(k=40)", "LocalKNN_ms"),
    ]:
        med = [r[key]["median"] for r in scaling]
        p25 = [r[key]["p25"] for r in scaling]
        p75 = [r[key]["p75"] for r in scaling]
        ax.plot(nv, med, marker="o", lw=2.2, color=colors[label], label=label)
        ax.fill_between(nv, p25, p75, color=colors[label], alpha=0.14)
    # Reference O(N^3) and O(N) slopes
    ax.plot(nv, scaling[-1]["ExactGP_ms"]["median"] * (nv / nv[-1]) ** 3, "--", color="#555", lw=1.1, alpha=0.7, label="Ref $O(N^3)$")
    ax.plot(nv, scaling[-1]["Nystrom_ms"]["median"] * (nv / nv[-1]), ":", color="#555", lw=1.2, alpha=0.7, label="Ref $O(N)$")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Training Size N (Friedman 5D, Fixed Shared Kernel)")
    ax.set_ylabel("Fit + Predict Runtime (ms, log)")
    ax.set_title("Runtime Scaling: Exact $O(N^3)$ vs Equal-Rank Approximations")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left", ncol=2)

    # Panel 2: Basis-Size Sweep
    ax = axes[0, 1]
    rv = [r["rank"] for r in rank_sweep]
    for label, key, col in [("Nystrom (M)", "Nystrom_rmse", "#2ca02c"), ("RFF (D)", "RFF_rmse", "#d62728")]:
        med = [r[key]["median"] for r in rank_sweep]
        p25 = [r[key]["p25"] for r in rank_sweep]
        p75 = [r[key]["p75"] for r in rank_sweep]
        ax.plot(rv, med, marker="s", lw=2.2, color=col, label=label)
        ax.fill_between(rv, p25, p75, color=col, alpha=0.15)
    ex_med = payload["exact_ref_rmse"]["median"]
    kn_med = payload["knn_ref_rmse"]["median"]
    ax.axhline(ex_med, color="#1f77b4", ls="--", lw=1.8, label=f"ExactGP ({ex_med:.3f})")
    ax.axhline(kn_med, color="#9467bd", ls=":", lw=1.8, label=f"LocalKNN k=40 ({kn_med:.3f})")
    ax.set_xlabel("Basis Size (M inducing points or D Fourier features)")
    ax.set_ylabel("Latent Test RMSE (lower better)")
    ax.set_title("Approximation Accuracy vs Basis Budget (N=1000)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right")

    # Panel 3: Latent Test RMSE (separate clean axis + IQR error bars)
    ax = axes[1, 0]
    names = list(cal_summary.keys())
    x = np.arange(len(names))
    rmses = [cal_summary[k]["rmse"]["median"] for k in names]
    rmse_err = [
        [cal_summary[k]["rmse"]["median"] - cal_summary[k]["rmse"]["p25"] for k in names],
        [cal_summary[k]["rmse"]["p75"] - cal_summary[k]["rmse"]["median"] for k in names],
    ]
    bars = ax.bar(x, rmses, yerr=rmse_err, capsize=4, color=[colors[k] for k in names], alpha=0.88, width=0.55)
    for b, val in zip(bars, rmses):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.008, f"{val:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=12, fontsize=9)
    ax.set_ylim(0, max(rmses) * 1.32)
    ax.set_ylabel("Latent Test RMSE (lower better)")
    ax.set_title("Latent Function Recovery (N=1000, M=D=96, Median ± IQR)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 4: Noisy-Target Gaussian NLL (separate clean axis + IQR error bars)
    ax = axes[1, 1]
    nlls = [cal_summary[k]["nll"]["median"] for k in names]
    nll_err = [
        [cal_summary[k]["nll"]["median"] - cal_summary[k]["nll"]["p25"] for k in names],
        [cal_summary[k]["nll"]["p75"] - cal_summary[k]["nll"]["median"] for k in names],
    ]
    bars = ax.bar(x, nlls, yerr=nll_err, capsize=4, color=[colors[k] for k in names], alpha=0.88, width=0.55)
    y_min = min(nlls) - 0.10
    y_max = max(nlls) + 0.12
    for b, val in zip(bars, nlls):
        offset = 0.012 if val >= 0 else -0.025
        va = "bottom" if val >= 0 else "top"
        ax.text(b.get_x() + b.get_width() / 2, val + offset, f"{val:.3f}", ha="center", va=va, fontsize=9, fontweight="bold")
    ax.axhline(0.0, color="#333", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=12, fontsize=9)
    ax.set_ylim(min(y_min, -0.35), max(y_max, 0.25))
    ax.set_ylabel("Noisy-Target Gaussian NLL (lower better)")
    ax.set_title("Predictive Uncertainty Calibration on Noisy y_te (Median ± IQR)")
    ax.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Gaussian Process Regression Scaling & Calibration Benchmark (8 Seeds, Single-Thread BLAS)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(RESULTS_DIR / "gp_benchmark.png")
    plt.close(fig)
    print(f"P01 V2 done: N=2400 ExactGP={scaling[-1]['ExactGP_ms']['median']:.2f}ms, Nystrom={scaling[-1]['Nystrom_ms']['median']:.2f}ms, RFF={scaling[-1]['RFF_ms']['median']:.2f}ms")


if __name__ == "__main__":
    main()
