"""High-Dimensional & Heavy-Tailed Covariance Estimators Benchmark."""
import json
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from estimators import (
    sample_covariance,
    ledoit_wolf_covariance,
    oas_covariance,
    tyler_m_covariance,
)


def make_true_covariance(p: int = 30, rho: float = 0.65) -> np.ndarray:
    idx = np.arange(p)
    cov = rho ** np.abs(idx[:, None] - idx[None, :])
    # Add heterogeneous variances
    scales = np.linspace(0.7, 1.5, p)
    return cov * np.outer(scales, scales)


def sample_data(cov: np.ndarray, n: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    p = cov.shape[0]
    L = np.linalg.cholesky(cov)
    Z = rng.standard_normal((n, p))
    X = Z @ L.T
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
    """Scale-invariant trace-normalized Frobenius error (fair for scatter estimators like Tyler)."""
    p = true_cov.shape[0]
    e_norm = est * (p / max(np.trace(est), 1e-12))
    t_norm = true_cov * (p / max(np.trace(true_cov), 1e-12))
    return float(np.linalg.norm(e_norm - t_norm, ord="fro") / np.linalg.norm(t_norm, ord="fro"))


def gmv_risk_ratio(est: np.ndarray, true_cov: np.ndarray) -> float:
    """Out-of-sample Global Minimum Variance portfolio volatility ratio vs Oracle."""
    p = true_cov.shape[0]
    ones = np.ones(p)
    est_reg = est + 1e-6 * np.eye(p)
    w_est = np.linalg.solve(est_reg, ones)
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
        "Tyler M-Est": lambda X: tyler_m_covariance(X, reg=0.05),
    }
    regimes = {
        "gaussian_well_posed": 300,
        "gaussian_high_dim": 45,
        "student_t3_heavy_tail": 120,
        "contaminated_outliers": 120,
    }
    seeds = list(range(200, 212))
    results = {"p": p, "regimes": {}, "pn_sweep": {}, "tail_sweep": {}}

    for rname, n in regimes.items():
        results["regimes"][rname] = {}
        for mname, fn in methods.items():
            ferrs, gmv_ratios, conds, times_ms = [], [], [], []
            for s in seeds:
                X = sample_data(true_cov, n, rname, np.random.default_rng(s))
                t0 = time.perf_counter()
                est = fn(X)
                dt = (time.perf_counter() - t0) * 1000.0
                ferrs.append(shape_frob_error(est, true_cov))
                gmv_ratios.append(gmv_risk_ratio(est, true_cov))
                evals = np.linalg.eigvalsh(est)
                conds.append(float(evals[-1] / max(evals[0], 1e-9)))
                times_ms.append(dt)
            results["regimes"][rname][mname] = {
                "shape_frob_mean": float(np.mean(ferrs)),
                "shape_frob_std": float(np.std(ferrs)),
                "gmv_ratio_mean": float(np.mean(gmv_ratios)),
                "gmv_ratio_std": float(np.std(gmv_ratios)),
                "cond_median": float(np.median(conds)),
                "time_ms_mean": float(np.mean(times_ms)),
            }

    # p/n sweep under Gaussian
    ns = [35, 50, 80, 150, 300]
    for mname, fn in methods.items():
        results["pn_sweep"][mname] = []
        for n in ns:
            vals = []
            for s in seeds[:6]:
                X = sample_data(true_cov, n, "gaussian_high_dim", np.random.default_rng(s))
                vals.append(shape_frob_error(fn(X), true_cov))
            results["pn_sweep"][mname].append({"p_over_n": round(p / n, 3), "shape_frob": float(np.mean(vals))})

    # Tail heaviness sweep (df = 2.3, 3, 5, 10, 50)
    dfs = [2.3, 3.0, 5.0, 10.0, 50.0]
    for mname, fn in methods.items():
        results["tail_sweep"][mname] = []
        for df in dfs:
            vals = []
            for s in seeds[:6]:
                rng = np.random.default_rng(s)
                L = np.linalg.cholesky(true_cov)
                Z = rng.standard_normal((120, p)) @ L.T
                g = rng.chisquare(df, size=120) / df
                X = Z / np.sqrt(g)[:, None]
                vals.append(shape_frob_error(fn(X), true_cov))
            results["tail_sweep"][mname].append({"df": df, "shape_frob": float(np.mean(vals))})

    os.makedirs(os.path.join(out_dir, "results"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    with open(os.path.join(out_dir, "results", "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    mnames = list(methods.keys())
    colors = ["#64748b", "#2563eb", "#059669", "#dc2626"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    r_keys = list(regimes.keys())
    r_labels = ["Gaussian\n(n=300, p/n=0.1)", "High-Dim\n(n=45, p/n=0.67)", "Student-t3\n(Heavy Tail)", "10% Outliers\n(8x Scale)"]
    x = np.arange(len(r_keys))
    w = 0.19

    ax = axes[0, 0]
    for i, m in enumerate(mnames):
        means = [results["regimes"][rk][m]["shape_frob_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["shape_frob_std"] for rk in r_keys]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[i], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Normalized Frobenius Error  [Lower = Better]")
    ax.set_title("A. Scale-Normalized Covariance Error Across 4 Regimes (p=30)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5, ncol=2)

    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        means = [results["regimes"][rk][m]["gmv_ratio_mean"] for rk in r_keys]
        ax.bar(x + (i - 1.5) * w, means, w, label=m, color=colors[i], alpha=0.9)
    ax.axhline(1.0, color="#0f172a", ls="--", lw=1.2, label="Oracle GMV = 1.0")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Out-of-Sample GMV Risk / Oracle  [Lower = Better]")
    ax.set_title("B. Minimum-Variance Portfolio Risk Ratio")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5, ncol=2)

    ax = axes[1, 0]
    for i, m in enumerate(mnames):
        xs = [pt["p_over_n"] for pt in results["pn_sweep"][m]]
        ys = [pt["shape_frob"] for pt in results["pn_sweep"][m]]
        ax.plot(xs, ys, marker="o", lw=2.0, color=colors[i], label=m)
    ax.set_title("C. High-Dimensional Concentration Sweep (Gaussian, p=30)")
    ax.set_xlabel("Concentration Ratio p / n")
    ax.set_ylabel("Normalized Frobenius Error")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5)

    ax = axes[1, 1]
    for i, m in enumerate(mnames):
        xs = [pt["df"] for pt in results["tail_sweep"][m]]
        ys = [pt["shape_frob"] for pt in results["tail_sweep"][m]]
        ax.plot(xs, ys, marker="s", lw=2.0, color=colors[i], label=m)
    ax.set_xscale("log")
    ax.set_title("D. Heavy-Tail Crossover Sweep (Student-t Degrees of Freedom)")
    ax.set_xlabel("Student-t Degrees of Freedom (nu, log scale)")
    ax.set_ylabel("Normalized Frobenius Error")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5)

    fig.suptitle("Covariance Estimators Benchmark: Sample vs Ledoit-Wolf vs OAS vs Tyler's M-Estimator", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(out_dir, "assets", "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P02 benchmark done.")


if __name__ == "__main__":
    run_benchmark(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
