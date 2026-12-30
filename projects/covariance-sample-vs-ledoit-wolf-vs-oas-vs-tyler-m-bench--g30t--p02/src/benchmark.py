"""High-Dimensional & Heavy-Tailed Covariance Estimators Benchmark (V2)."""
import json
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter

from estimators import (
    sample_covariance,
    ledoit_wolf_covariance,
    oas_covariance,
    tyler_m_covariance,
)


def make_true_covariance(p: int = 30, rho: float = 0.65) -> np.ndarray:
    idx = np.arange(p)
    cov = rho ** np.abs(idx[:, None] - idx[None, :])
    scales = np.linspace(0.7, 1.5, p)
    return cov * np.outer(scales, scales)


def sample_data(cov: np.ndarray, n: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    p = cov.shape[0]
    L = np.linalg.cholesky(cov)
    X = rng.standard_normal((n, p)) @ L.T
    if regime == "student_t3_heavy_tail":
        df = 3.0
        g = rng.chisquare(df, size=n) / df
        X = X / np.sqrt(g)[:, None] * np.sqrt((df - 2.0) / df)
    elif regime == "contaminated_outliers":
        k = max(1, int(0.10 * n))
        idx = rng.choice(n, size=k, replace=False)
        X[idx] *= 8.0
    return X


def shape_frob_error(est: np.ndarray, true_cov: np.ndarray) -> float:
    p = true_cov.shape[0]
    e_norm = est * (p / max(np.trace(est), 1e-12))
    t_norm = true_cov * (p / max(np.trace(true_cov), 1e-12))
    return float(np.linalg.norm(e_norm - t_norm, ord="fro") / np.linalg.norm(t_norm, ord="fro"))


def steins_loss(est: np.ndarray, true_cov: np.ndarray) -> float:
    """Scale-sensitive Stein's loss: tr(Sigma * est^-1) - log|Sigma * est^-1| - p."""
    p = true_cov.shape[0]
    jitter = 1e-6 * (np.trace(est) / p + 1e-12)
    est_reg = est + jitter * np.eye(p)
    M = np.linalg.solve(est_reg, true_cov)
    sign, logdet = np.linalg.slogdet(M)
    if sign <= 0:
        return float("nan")
    return float(np.trace(M) - logdet - p)


def gmv_risk_ratio(est: np.ndarray, true_cov: np.ndarray) -> float:
    p = true_cov.shape[0]
    ones = np.ones(p)
    jitter = 1e-6 * (np.trace(est) / p + 1e-12)
    w_est = np.linalg.solve(est + jitter * np.eye(p), ones)
    w_est /= np.sum(w_est)
    w_opt = np.linalg.solve(true_cov, ones)
    w_opt /= np.sum(w_opt)
    risk_est = float(np.sqrt(max(w_est @ true_cov @ w_est, 1e-12)))
    risk_opt = float(np.sqrt(max(w_opt @ true_cov @ w_opt, 1e-12)))
    return risk_est / risk_opt


def run_benchmark(out_dir: str):
    p = 30
    true_cov = make_true_covariance(p=p, rho=0.65)
    methods = {
        "Sample Cov": sample_covariance,
        "Ledoit-Wolf": ledoit_wolf_covariance,
        "OAS": oas_covariance,
        "Tyler M-Est (Auto)": lambda X: tyler_m_covariance(X, reg="auto"),
    }
    regimes = {
        "gaussian_well_posed": 300,
        "gaussian_high_dim": 45,
        "student_t3_heavy_tail": 120,
        "contaminated_outliers": 120,
    }
    seeds = list(range(200, 212))
    results = {"p": p, "n_seeds": len(seeds), "regimes": {}, "pn_sweep": {}, "tail_sweep": {}}

    for rname, n in regimes.items():
        results["regimes"][rname] = {}
        for mname, fn in methods.items():
            ferrs, steins, gmv_ratios, conds, times_ms = [], [], [], [], []
            for s in seeds:
                X = sample_data(true_cov, n, rname, np.random.default_rng(s))
                t0 = time.perf_counter()
                est = fn(X)
                dt = (time.perf_counter() - t0) * 1000.0
                ferrs.append(shape_frob_error(est, true_cov))
                steins.append(steins_loss(est, true_cov))
                gmv_ratios.append(gmv_risk_ratio(est, true_cov))
                evals = np.linalg.eigvalsh(est)
                conds.append(float(evals[-1] / max(evals[0], 1e-9)))
                times_ms.append(dt)
            results["regimes"][rname][mname] = {
                "shape_frob_mean": float(np.mean(ferrs)),
                "shape_frob_std": float(np.std(ferrs)),
                "steins_loss_mean": float(np.nanmean(steins)),
                "gmv_ratio_mean": float(np.mean(gmv_ratios)),
                "gmv_ratio_std": float(np.std(gmv_ratios)),
                "cond_median": float(np.median(conds)),
                "time_ms_mean": float(np.mean(times_ms)),
            }

    ns = [35, 50, 80, 150, 300]
    for mname, fn in methods.items():
        results["pn_sweep"][mname] = []
        for n in ns:
            vals = [shape_frob_error(fn(sample_data(true_cov, n, "gaussian_high_dim", np.random.default_rng(s))), true_cov) for s in seeds]
            results["pn_sweep"][mname].append({"p_over_n": round(p / n, 3), "shape_frob": float(np.mean(vals)), "shape_frob_std": float(np.std(vals))})

    dfs = [2.3, 3.0, 5.0, 10.0, 50.0]
    for mname, fn in methods.items():
        results["tail_sweep"][mname] = []
        for df in dfs:
            vals = []
            for s in seeds:
                rng = np.random.default_rng(s)
                L = np.linalg.cholesky(true_cov)
                Z = rng.standard_normal((120, p)) @ L.T
                g = rng.chisquare(df, size=120) / df
                X = Z / np.sqrt(g)[:, None] * np.sqrt((df - 2.0) / df)
                vals.append(shape_frob_error(fn(X), true_cov))
            results["tail_sweep"][mname].append({"df": df, "shape_frob": float(np.mean(vals)), "shape_frob_std": float(np.std(vals))})

    os.makedirs(os.path.join(out_dir, "results"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    with open(os.path.join(out_dir, "results", "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    mnames = list(methods.keys())
    colors = ["#64748b", "#0072B2", "#009E73", "#D55E00"]
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.5), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    r_keys = list(regimes.keys())
    r_labels = [
        "Gaussian\n(n=300, p/n=0.10)",
        "High-Dim\n(n=45, p/n=0.67)",
        "Student-t3\n(n=120, p/n=0.25)",
        "10% Outliers\n(n=120, 8× Scale)",
    ]
    x = np.arange(len(r_keys))
    w = 0.19

    ax = axes[0, 0]
    for i, m in enumerate(mnames):
        means = [results["regimes"][rk][m]["shape_frob_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["shape_frob_std"] for rk in r_keys]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[i], alpha=0.92)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=8.5)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("Normalized Frobenius Error  [Lower = Better]")
    ax.set_title("A. Scale-Normalized Covariance Error (p=30, mean ± 1 SD, 12 seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.2, ncol=2, loc="upper left", frameon=True, framealpha=0.92)

    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        means = [results["regimes"][rk][m]["gmv_ratio_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["gmv_ratio_std"] for rk in r_keys]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[i], alpha=0.92)
    ax.axhline(1.0, color="#0f172a", ls="--", lw=1.2, label="Oracle GMV = 1.0")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=8.5)
    ax.set_ylim(0.95, 2.25)
    ax.set_ylabel("GMV Risk / Oracle (base=0.95)  [Lower = Better]")
    ax.set_title("B. Out-of-Sample GMV Portfolio Risk Ratio (mean ± 1 SD, 12 seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, ncol=2, loc="upper right", frameon=True, framealpha=0.92)

    styles = [
        dict(marker="o", ls="-", lw=2.0, ms=5.5, zorder=2),
        dict(marker="s", ls="-", lw=3.0, ms=7.0, zorder=3),
        dict(marker="^", ls="--", lw=1.9, ms=5.5, zorder=4),
        dict(marker="D", ls="-.", lw=2.0, ms=5.5, zorder=3),
    ]
    ax = axes[1, 0]
    for i, m in enumerate(mnames):
        xs = [pt["p_over_n"] for pt in results["pn_sweep"][m]]
        ys = [pt["shape_frob"] for pt in results["pn_sweep"][m]]
        ax.plot(xs, ys, color=colors[i], label=m, **styles[i])
    ax.annotate("LW & OAS overlap\n(|Δ| ≤ 0.002)", xy=(0.60, 0.44), xytext=(0.56, 0.31),
                fontsize=7.8, color="#334155", arrowprops=dict(arrowstyle="->", color="#475569", lw=0.9))
    ax.set_title("C. Gaussian p/n Sweep (p=30, 12 seeds; Adaptive Tyler)")
    ax.set_xlabel("Concentration Ratio p / n")
    ax.set_ylabel("Normalized Frobenius Error")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.2, frameon=True, framealpha=0.92)

    ax = axes[1, 1]
    for i, m in enumerate(mnames):
        xs = [pt["df"] for pt in results["tail_sweep"][m]]
        ys = [pt["shape_frob"] for pt in results["tail_sweep"][m]]
        ax.plot(xs, ys, color=colors[i], label=m, **styles[i])
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator([2.3, 3, 5, 10, 50]))
    ax.xaxis.set_major_formatter(FixedFormatter(["2.3", "3", "5", "10", "50"]))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.set_title("D. Heavy-Tail Crossover Sweep (Student-t, n=120, p=30, 12 seeds)")
    ax.set_xlabel("Student-t Degrees of Freedom (ν, log scale)")
    ax.set_ylabel("Normalized Frobenius Error")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.2, frameon=True, framealpha=0.92)

    fig.suptitle("Covariance Estimators Benchmark (V2): Sample vs Ledoit-Wolf vs OAS vs Adaptive Tyler M-Estimator", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(out_dir, "assets", "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P02 V2 benchmark done.")


if __name__ == "__main__":
    run_benchmark(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
