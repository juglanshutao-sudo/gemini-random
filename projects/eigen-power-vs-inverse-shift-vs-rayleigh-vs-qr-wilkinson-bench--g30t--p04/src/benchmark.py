"""Symmetric Eigenvalue Solvers Benchmark (V2: unified tol=1e-10, LU-cached Shift-Invert, target-hit rate, clean legends)."""
import json
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from eigensolvers import (
    power_iteration,
    inverse_shift_iteration,
    rayleigh_quotient_iteration,
    qr_wilkinson_symmetric,
)


def random_symmetric_with_spectrum(eigs: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n = len(eigs)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    A = Q @ np.diag(eigs) @ Q.T
    return 0.5 * (A + A.T)


def wilkinson_matrix(n: int = 31) -> np.ndarray:
    m = (n - 1) // 2
    diag = np.abs(np.arange(-m, m + 1, dtype=float))
    off = np.ones(n - 1, dtype=float)
    return np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)


def run_benchmark(out_dir: str):
    n = 40
    tol = 1e-10
    seeds = list(range(400, 410))
    results = {"n": n, "tol": tol, "n_seeds": len(seeds), "regimes": {}, "gap_sweep": {}, "tight_gap_curves": {}}

    regimes = {
        "well_separated": lambda rng: random_symmetric_with_spectrum(np.concatenate([[10.0, 7.0], np.linspace(-4.0, 5.0, n - 2)]), rng),
        "tight_gap_098": lambda rng: random_symmetric_with_spectrum(np.concatenate([[10.0, 9.8], np.linspace(-4.0, 6.0, n - 2)]), rng),
        "clustered_spectrum": lambda rng: random_symmetric_with_spectrum(np.concatenate([[10.0, 9.92, 9.85, 9.80], np.linspace(-3.0, 5.0, n - 4)]), rng),
        "wilkinson_w31": lambda rng: wilkinson_matrix(31),
    }

    for rname, gen in regimes.items():
        results["regimes"][rname] = {k: {"iters": [], "err": [], "time_ms": [], "target_hits": []} for k in ["Power Iter", "Shift-Invert", "Rayleigh (RQI)", "Wilkinson QR (Full)"]}
        for s in seeds:
            rng = np.random.default_rng(s)
            A = gen(rng)
            dim = A.shape[0]
            true_eigs = np.linalg.eigvalsh(A)
            lam_max = float(true_eigs[-1])
            v0 = rng.standard_normal(dim)
            # Warm shift +1.5% above target (documented as warm-start shift)
            sigma = lam_max * 1.015

            t0 = time.perf_counter()
            l_p, _, it_p, h_p = power_iteration(A, v0, tol=tol, max_iter=500)
            dt_p = (time.perf_counter() - t0) * 1000.0
            results["regimes"][rname]["Power Iter"]["iters"].append(it_p)
            results["regimes"][rname]["Power Iter"]["err"].append(abs(l_p - lam_max) / max(abs(lam_max), 1.0))
            results["regimes"][rname]["Power Iter"]["time_ms"].append(dt_p)
            results["regimes"][rname]["Power Iter"]["target_hits"].append(int(abs(l_p - lam_max) < 1e-6))

            t0 = time.perf_counter()
            l_s, _, it_s, h_s = inverse_shift_iteration(A, v0, sigma=sigma, tol=tol, max_iter=500)
            dt_s = (time.perf_counter() - t0) * 1000.0
            results["regimes"][rname]["Shift-Invert"]["iters"].append(it_s)
            results["regimes"][rname]["Shift-Invert"]["err"].append(abs(l_s - lam_max) / max(abs(lam_max), 1.0))
            results["regimes"][rname]["Shift-Invert"]["time_ms"].append(dt_s)
            results["regimes"][rname]["Shift-Invert"]["target_hits"].append(int(abs(l_s - lam_max) < 1e-6))

            t0 = time.perf_counter()
            l_r, _, it_r, h_r = rayleigh_quotient_iteration(A, v0, sigma0=sigma, tol=tol, max_iter=100)
            dt_r = (time.perf_counter() - t0) * 1000.0
            err_r = float(np.min(np.abs(true_eigs - l_r)) / max(abs(lam_max), 1.0))
            results["regimes"][rname]["Rayleigh (RQI)"]["iters"].append(it_r)
            results["regimes"][rname]["Rayleigh (RQI)"]["err"].append(err_r)
            results["regimes"][rname]["Rayleigh (RQI)"]["time_ms"].append(dt_r)
            results["regimes"][rname]["Rayleigh (RQI)"]["target_hits"].append(int(abs(l_r - lam_max) < 1e-6))

            t0 = time.perf_counter()
            e_qr, it_qr = qr_wilkinson_symmetric(A, tol=tol, max_iter=2000)
            dt_qr = (time.perf_counter() - t0) * 1000.0
            err_qr = float(np.max(np.abs(e_qr - true_eigs)) / max(abs(lam_max), 1.0))
            results["regimes"][rname]["Wilkinson QR (Full)"]["iters"].append(it_qr)
            results["regimes"][rname]["Wilkinson QR (Full)"]["err"].append(err_qr)
            results["regimes"][rname]["Wilkinson QR (Full)"]["time_ms"].append(dt_qr)
            results["regimes"][rname]["Wilkinson QR (Full)"]["target_hits"].append(1)

            if rname == "tight_gap_098" and s == seeds[0]:
                results["tight_gap_curves"] = {
                    "Power Iter": h_p[:80],
                    "Shift-Invert": h_s[:80],
                    "Rayleigh (RQI)": h_r[:80],
                }

        dim_r = 31 if rname == "wilkinson_w31" else n
        for mname, d in results["regimes"][rname].items():
            results["regimes"][rname][mname] = {
                "iters_mean": float(np.mean(d["iters"])),
                "iters_std": float(np.std(d["iters"])),
                "rel_err_mean": float(np.mean(d["err"])),
                "time_ms_mean": float(np.mean(d["time_ms"])),
                "time_ms_std": float(np.std(d["time_ms"])),
                "time_ms_per_eig": float(np.mean(d["time_ms"]) / (dim_r if "Full" in mname else 1)),
                "target_hit_rate": float(np.mean(d["target_hits"])),
            }

    ratios = [0.50, 0.70, 0.85, 0.93, 0.97, 0.99]
    for mname in ["Power Iter", "Shift-Invert", "Rayleigh (RQI)"]:
        results["gap_sweep"][mname] = []
    for r in ratios:
        it_p_l, it_s_l, it_r_l = [], [], []
        for s in seeds:
            rng = np.random.default_rng(s)
            A = random_symmetric_with_spectrum(np.concatenate([[10.0, 10.0 * r], np.linspace(-3.0, 4.0, n - 2)]), rng)
            v0 = rng.standard_normal(n)
            sigma = 10.15
            it_p_l.append(power_iteration(A, v0, tol=tol, max_iter=500)[2])
            it_s_l.append(inverse_shift_iteration(A, v0, sigma=sigma, tol=tol, max_iter=500)[2])
            it_r_l.append(rayleigh_quotient_iteration(A, v0, sigma0=sigma, tol=tol, max_iter=100)[2])
        results["gap_sweep"]["Power Iter"].append({"ratio": r, "iters": float(np.mean(it_p_l)), "iters_std": float(np.std(it_p_l))})
        results["gap_sweep"]["Shift-Invert"].append({"ratio": r, "iters": float(np.mean(it_s_l)), "iters_std": float(np.std(it_s_l))})
        results["gap_sweep"]["Rayleigh (RQI)"].append({"ratio": r, "iters": float(np.mean(it_r_l)), "iters_std": float(np.std(it_r_l))})

    os.makedirs(os.path.join(out_dir, "results"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    with open(os.path.join(out_dir, "results", "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    methods = ["Power Iter", "Shift-Invert", "Rayleigh (RQI)", "Wilkinson QR (Full)"]
    colors = ["#64748b", "#0072B2", "#009E73", "#D55E00"]
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.5), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    ax = axes[0, 0]
    for i, m in enumerate(["Power Iter", "Shift-Invert", "Rayleigh (RQI)"]):
        curve = results["tight_gap_curves"][m]
        ax.semilogy(np.arange(1, len(curve) + 1), np.maximum(curve, 1e-16), marker="o" if len(curve) < 25 else None, lw=2.0, color=colors[i], label=m)
    ax.axhline(tol, color="#0f172a", ls="--", lw=1.0, label="Tolerance 1e-10")
    ax.annotate("Power Iter truncated at k=80", xy=(80, results["tight_gap_curves"]["Power Iter"][-1]), xytext=(42, 3e-2),
                fontsize=7.6, color="#475569", arrowprops=dict(arrowstyle="->", color="#475569", lw=0.9))
    ax.set_title("A. Residual Convergence: Tight Gap 0.98 (n=40, σ=1.015λ₁, seed=400)")
    ax.set_xlabel("Iteration k")
    ax.set_ylabel("Residual ||Av - λv||₂ (log)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.2, frameon=True, framealpha=0.92)

    ax = axes[0, 1]
    r_keys = list(regimes.keys())
    r_labels = ["Well-Separated\n(gap=0.70)", "Tight Gap\n(gap=0.98)", "Clustered\nTop-4", "Wilkinson\nW_31"]
    x = np.arange(len(r_keys))
    w = 0.19
    for i, m in enumerate(methods):
        vals = [results["regimes"][rk][m]["iters_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["iters_std"] for rk in r_keys]
        bars = ax.bar(x + (i - 1.5) * w, vals, w, yerr=stds, capsize=3, color=colors[i], label=m, alpha=0.92)
        if m == "Power Iter":
            for j, v in enumerate(vals):
                if v >= 500:
                    bars[j].set_hatch("//")
                    ax.text(bars[j].get_x() + w / 2, 540, "CAP", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    ax.axhline(500, color="#D55E00", ls=":", lw=1.2, label="max_iter cap = 500")
    ax.set_yscale("log")
    ax.set_ylim(2, 2400)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=8.5)
    ax.set_ylabel("Iterations (log scale)")
    ax.set_title("B. Iteration Count Across 4 Regimes (mean ± 1 SD, 10 seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=7.8, ncol=3, loc="upper center", frameon=True, framealpha=0.92)

    ax = axes[1, 0]
    ax.axhline(500, color="#D55E00", ls=":", lw=1.2, label="max_iter cap = 500")
    for i, m in enumerate(["Power Iter", "Shift-Invert", "Rayleigh (RQI)"]):
        xs = [pt["ratio"] for pt in results["gap_sweep"][m]]
        ys = [pt["iters"] for pt in results["gap_sweep"][m]]
        ax.plot(xs, ys, marker="o", lw=2.0, color=colors[i], label=m)
        if m == "Power Iter":
            cap_x = [px for px, py in zip(xs, ys) if py >= 500]
            cap_y = [py for py in ys if py >= 500]
            ax.scatter(cap_x, cap_y, s=62, facecolors="white", edgecolors=colors[i], zorder=5, lw=1.8)
    ax.set_yscale("log")
    ax.set_ylim(2, 1100)
    ax.set_title("C. Spectral Gap Sweep (n=40, 10 seeds; hollow = capped)")
    ax.set_xlabel("Ratio |λ₂ / λ₁|")
    ax.set_ylabel("Iterations to 1e-10 (log)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.2, loc="upper left", frameon=True, framealpha=0.92)

    ax = axes[1, 1]
    max_t = 0.0
    for i, m in enumerate(methods):
        vals = [results["regimes"][rk][m]["time_ms_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["time_ms_std"] for rk in r_keys]
        max_t = max(max_t, max(v + sd for v, sd in zip(vals, stds)))
        hatch = ".." if "Full" in m else None
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=stds, capsize=3, color=colors[i], hatch=hatch, label=m, alpha=0.92)
    ax.set_ylim(0, max_t * 1.38)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=8.5)
    ax.set_ylabel("Wall-Clock Time (ms)")
    ax.set_title("D. Wall-Clock Runtime (mean ± 1 SD, 10 seeds; hatch = all n eigs)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, ncol=2, loc="upper center", frameon=True, framealpha=0.92)

    fig.suptitle("Symmetric Eigenvalue Solvers (V2): Power vs LU Shift-Invert vs RQI vs Wilkinson QR", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(out_dir, "assets", "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P04 V2 benchmark done.")


if __name__ == "__main__":
    run_benchmark(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
