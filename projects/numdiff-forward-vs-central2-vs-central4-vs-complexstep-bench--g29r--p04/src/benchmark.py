import cmath, json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from stencils import forward_diff, central_diff_2, central_diff_4, complex_step_diff


def f_analytic(x):
    if isinstance(x, complex):
        return cmath.exp(x) / (cmath.cos(x) ** 3 + cmath.sin(x) ** 3)
    return math.exp(x) / (math.cos(x) ** 3 + math.sin(x) ** 3)


def f_analytic_exact_deriv(x):
    c, s = math.cos(x), math.sin(x)
    denom = c ** 3 + s ** 3
    ddenom = 3.0 * (s ** 2 * c - c ** 2 * s)
    return math.exp(x) * (denom - ddenom) / (denom ** 2)


def f_oscillatory(x):
    if isinstance(x, complex):
        return cmath.exp(-0.3 * x) * cmath.sin(5.0 * x)
    return math.exp(-0.3 * x) * math.sin(5.0 * x)


def f_oscillatory_exact_deriv(x):
    return math.exp(-0.3 * x) * (5.0 * math.cos(5.0 * x) - 0.3 * math.sin(5.0 * x))


def fit_truncation_slope(hs, errs, lo_h, hi_h):
    mask = (hs >= lo_h) & (hs <= hi_h) & (errs > 0)
    if np.sum(mask) < 3:
        return None
    slope, _ = np.polyfit(np.log10(hs[mask]), np.log10(errs[mask]), 1)
    return round(float(slope), 2)


def run_benchmark():
    hs = np.geomspace(1e-16, 1e-1, 31)
    methods = [
        ("Forward", r"Forward $\mathcal{O}(h)$", forward_diff, 2, "#d62728", "s", (1e-5, 1e-1)),
        ("Central-2", r"Central-2 $\mathcal{O}(h^2)$", central_diff_2, 2, "#ff7f0e", "^", (1e-4, 1e-1)),
        ("Central-4", r"Central-4 $\mathcal{O}(h^4)$", central_diff_4, 4, "#2ca02c", "D", (1e-3, 1e-1)),
        ("ComplexStep", r"Complex-Step $\mathcal{O}(h^2)$", complex_step_diff, 1, "#1f77b4", "o", (1e-6, 1e-1)),
    ]
    cases = [
        ("MartinsAnalytic", f_analytic, f_analytic_exact_deriv, [0.4, 0.8, 1.2, 1.5, 1.8]),
        ("OscillatoryDamped", f_oscillatory, f_oscillatory_exact_deriv, [0.3, 0.5, 0.7, 1.1, 1.4]),
    ]
    results = {"hs": [float(h) for h in hs], "cases": {}, "caveats": {}}

    for cname, fn, exact_fn, x_grid in cases:
        results["cases"][cname] = {"x_points": x_grid}
        for key, _lbl, mfn, evals, _col, _mk, (slo, shi) in methods:
            all_errs = []
            for x0 in x_grid:
                exact = exact_fn(x0)
                all_errs.append([abs(mfn(fn, x0, float(h)) - exact) / abs(exact) for h in hs])
            mat = np.array(all_errs)
            med = np.median(mat, axis=0)
            q25 = np.percentile(mat, 25, axis=0)
            q75 = np.percentile(mat, 75, axis=0)
            # Runtime for 2000 evals at h=1e-5
            t0 = time.perf_counter()
            for _ in range(2000):
                mfn(fn, x_grid[2], 1e-5)
            us_per_call = (time.perf_counter() - t0) * 1e6 / 2000.0
            nonzero_idx = np.where(med > 0)[0]
            opt_idx = int(np.argmin(med))
            results["cases"][cname][key] = {
                "evals_per_call": evals,
                "us_per_call": round(us_per_call, 3),
                "empirical_slope": fit_truncation_slope(hs, med, slo, shi),
                "min_median_rel_err": float(med[opt_idx]),
                "opt_h": float(hs[opt_idx]),
                "exact_zero_count": int(np.sum(med == 0.0)),
                "median_rel_err": [float(v) for v in med],
                "q25_rel_err": [float(v) for v in q25],
                "q75_rel_err": [float(v) for v in q75],
            }

    # Honest caveats: (1) noisy evaluation (eta=1e-8) & (2) large |x|=1e6 scaling
    rng = np.random.default_rng(42)
    noise_vals = rng.normal(0.0, 1e-8, 200)
    f_noisy = lambda x: math.sin(x) + 1e-8 * math.sin(1e5 * x)
    exact_noisy = math.cos(1.0)
    results["caveats"]["noisy_1e-8_at_h_1e-5"] = {
        "Forward": abs(forward_diff(f_noisy, 1.0, 1e-5) - exact_noisy),
        "Central-2": abs(central_diff_2(f_noisy, 1.0, 1e-5) - exact_noisy),
        "Central-4": abs(central_diff_4(f_noisy, 1.0, 1e-5) - exact_noisy),
    }
    x_big = 1e6
    results["caveats"]["large_x_1e6_unscaled_vs_scaled_h_1e-11"] = {
        "Central-2_unscaled_h1e-11": abs(central_diff_2(math.sin, x_big, 1e-11) - math.cos(x_big)),
        "Central-2_scaled_h1e-11_times_x": abs(central_diff_2(math.sin, x_big, 1e-11 * x_big) - math.cos(x_big)),
        "ComplexStep_unscaled_h1e-11": abs(complex_step_diff(cmath.sin, x_big, 1e-11) - math.cos(x_big)),
    }

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # 2-panel plot with shared top legend (zero overlap!), distinct exact-0.0 floor markers, mathtext
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.2), dpi=150)
    floor_y = 2.5e-17
    for ax, (prefix, (cname, _, _, _)) in zip(axes, [("A. ", cases[0]), ("B. ", cases[1])]):
        for key, lbl, _mfn, _ev, col, mk, _sr in methods:
            med = np.array(results["cases"][cname][key]["median_rel_err"])
            q25 = np.array(results["cases"][cname][key]["q25_rel_err"])
            q75 = np.array(results["cases"][cname][key]["q75_rel_err"])
            pos = med > 0
            ax.loglog(hs[pos], med[pos], marker=mk, markersize=4.5, linewidth=1.8, color=col, label=lbl)
            ax.fill_between(hs[pos], np.maximum(q25[pos], floor_y), np.maximum(q75[pos], floor_y), color=col, alpha=0.14)
            zeros = ~pos
            if np.any(zeros):
                ax.loglog(hs[zeros], np.full(np.sum(zeros), floor_y), marker="v", linestyle="none",
                          markersize=5.5, markerfacecolor="white", markeredgecolor=col, markeredgewidth=1.4)
        ax.axhline(2.22e-16, color="#555555", linestyle=":", linewidth=1.2, label=r"IEEE-754 $\varepsilon_{\mathrm{mach}}$ ($2.2\times 10^{-16}$)")
        ax.axhline(floor_y, color="#999999", linestyle="--", linewidth=0.9)
        ax.text(3e-16, floor_y * 1.35, "open triangles: exact float64 (0.0)", fontsize=8, color="#444444")
        ax.set_ylim(1.5e-17, 2.0)
        ax.set_title(f"{prefix}{cname} (median over 5 $x_0$ points)", fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Step Size $h$ (log scale)")
        ax.set_ylabel(r"Relative Error $|\hat{f}'-f'|/|f'|$ (log scale)")
        ax.grid(True, alpha=0.3)

    h0, l0 = axes[0].get_legend_handles_labels()
    fig.legend(h0, l0, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=5, frameon=True, fontsize=8.8)
    fig.suptitle("Numerical Differentiation Benchmark (Truncation vs Subtractive Cancellation)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
