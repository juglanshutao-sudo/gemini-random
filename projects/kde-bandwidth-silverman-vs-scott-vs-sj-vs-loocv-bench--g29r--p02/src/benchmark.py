import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from kde_selectors import bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv, evaluate_kde


def norm_pdf(x, mu, sd):
    return np.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2.0 * math.pi))


def make_regimes():
    def gaussian(rng, n):
        return rng.normal(0.0, 1.0, n), lambda g: norm_pdf(g, 0.0, 1.0)

    def bimodal(rng, n):
        comp = rng.random(n) < 0.5
        x = np.where(comp, rng.normal(-1.8, 0.45, n), rng.normal(1.8, 0.45, n))
        return x, lambda g: 0.5 * norm_pdf(g, -1.8, 0.45) + 0.5 * norm_pdf(g, 1.8, 0.45)

    def claw_trimodal(rng, n):
        # Standardized i.i.d. draws across all regimes
        comp = rng.integers(0, 3, size=n)
        means = np.array([-2.2, 0.0, 2.2])[comp]
        sds = np.array([0.3, 0.25, 0.3])[comp]
        x = rng.normal(means, sds)
        return x, lambda g: (norm_pdf(g, -2.2, 0.3) + norm_pdf(g, 0.0, 0.25) + norm_pdf(g, 2.2, 0.3)) / 3.0

    def skewed_mix(rng, n):
        comp = rng.random(n) < 0.7
        x = np.where(comp, rng.normal(-0.8, 0.45, n), rng.normal(1.2, 1.1, n))
        return x, lambda g: 0.7 * norm_pdf(g, -0.8, 0.45) + 0.3 * norm_pdf(g, 1.2, 1.1)

    return [
        ("Gaussian", gaussian),
        ("Bimodal Mix", bimodal),
        ("Claw Trimodal", claw_trimodal),
        ("Skewed Mix", skewed_mix),
    ]


def oracle_bandwidth(x, grid, true_y):
    cand = np.geomspace(0.05, 1.5, 40)
    best_h, best_ise = float(cand[0]), float("inf")
    for h in cand:
        est = evaluate_kde(x, grid, float(h))
        ise = float(np.trapezoid((est - true_y) ** 2, grid))
        if ise < best_ise:
            best_ise, best_h = ise, float(h)
    return best_h, best_ise


def run_benchmark(n=240, seeds=25):
    grid = np.linspace(-4.8, 4.8, 320)
    selectors = {
        "Silverman": bw_silverman,
        "Scott": bw_scott,
        "Sheather-Jones (STE)": bw_sheather_jones,
        "LSCV (Refined)": bw_loocv_lscv,
    }
    # Warm-up all selectors
    warm_x = np.random.default_rng(0).normal(0.0, 1.0, n)
    for sfn in selectors.values():
        sfn(warm_x)

    results = {"n": n, "seeds": seeds, "regimes": {}, "demo_seed_100_claw_bw": {}}
    for rname, gen in make_regimes():
        results["regimes"][rname] = {}
        oracle_ises = []
        samples_list = []
        true_y = None
        for sd in range(seeds):
            x, pdf = gen(np.random.default_rng(100 + sd), n)
            if true_y is None:
                true_y = pdf(grid)
            _, o_ise = oracle_bandwidth(x, grid, true_y)
            oracle_ises.append(o_ise)
            samples_list.append(x)
        results["regimes"][rname]["Oracle"] = {
            "ise_median": round(float(np.median(oracle_ises)), 6),
            "ise_q25": round(float(np.percentile(oracle_ises, 25)), 6),
            "ise_q75": round(float(np.percentile(oracle_ises, 75)), 6),
        }
        for sname, sfn in selectors.items():
            ises, bws, times = [], [], []
            for x in samples_list:
                t0 = time.perf_counter()
                h = sfn(x)
                times.append((time.perf_counter() - t0) * 1000.0)
                est = evaluate_kde(x, grid, h)
                ises.append(float(np.trapezoid((est - true_y) ** 2, grid)))
                bws.append(h)
            arr_ise = np.array(ises)
            arr_t = np.array(times)
            results["regimes"][rname][sname] = {
                "ise_mean": round(float(np.mean(arr_ise)), 6),
                "ise_sd_sample": round(float(np.std(arr_ise, ddof=1)), 6),
                "ise_median": round(float(np.median(arr_ise)), 6),
                "ise_q25": round(float(np.percentile(arr_ise, 25)), 6),
                "ise_q75": round(float(np.percentile(arr_ise, 75)), 6),
                "bw_mean": round(float(np.mean(bws)), 4),
                "time_ms_median": round(float(np.median(arr_t)), 4),
                "time_ms_q25": round(float(np.percentile(arr_t, 25)), 4),
                "time_ms_q75": round(float(np.percentile(arr_t, 75)), 4),
            }

    # Demo Claw Trimodal seed=100 persisted to JSON
    x_demo, pdf_demo = make_regimes()[2][1](np.random.default_rng(100), n)
    for sname, sfn in selectors.items():
        results["demo_seed_100_claw_bw"][sname] = round(float(sfn(x_demo)), 4)

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # 3-panel plot: A. Median ISE + IQR, B. Claw Trimodal Fit (no legend overlap), C. Runtime Trade-off
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=150)
    colors = {
        "Silverman": "#7f7f7f",
        "Scott": "#1f77b4",
        "Sheather-Jones (STE)": "#2ca02c",
        "LSCV (Refined)": "#d62728",
    }
    rnames = [r[0] for r in make_regimes()]
    x_pos = np.arange(len(rnames))
    w = 0.19

    for idx, sname in enumerate(selectors):
        meds = [results["regimes"][r][sname]["ise_median"] for r in rnames]
        lo = [max(0.0, results["regimes"][r][sname]["ise_median"] - results["regimes"][r][sname]["ise_q25"]) for r in rnames]
        hi = [max(0.0, results["regimes"][r][sname]["ise_q75"] - results["regimes"][r][sname]["ise_median"]) for r in rnames]
        axes[0].bar(x_pos + (idx - 1.5) * w, meds, w, yerr=[lo, hi], capsize=2.5, label=sname, color=colors[sname])
    axes[0].set_xticks(x_pos)
    axes[0].set_xticklabels(rnames, fontsize=8.5)
    axes[0].set_ylabel("Median ISE (IQR, 25 i.i.d. seeds)")
    axes[0].set_title(f"A. Density Accuracy ($n={n}$, 25 seeds)", fontsize=10.5, fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.3)

    axes[1].plot(grid, pdf_demo(grid), "k-", linewidth=2.2, label="True Density")
    for sname in selectors:
        h = results["demo_seed_100_claw_bw"][sname]
        axes[1].plot(grid, evaluate_kde(x_demo, grid, h), linewidth=1.7, color=colors[sname], label=f"{sname} ($h={h:.2f}$)")
    axes[1].set_ylim(-0.02, 0.62)
    axes[1].set_title("B. Claw Trimodal Fit (seed=100)", fontsize=10.5, fontweight="bold")
    axes[1].set_xlabel("$x$")
    axes[1].set_ylabel("Density")
    axes[1].grid(True, alpha=0.3)

    snames = list(selectors.keys())
    rt_meds = [results["regimes"]["Claw Trimodal"][s]["time_ms_median"] for s in snames]
    rt_lo = [max(0.0, results["regimes"]["Claw Trimodal"][s]["time_ms_median"] - results["regimes"]["Claw Trimodal"][s]["time_ms_q25"]) for s in snames]
    rt_hi = [max(0.0, results["regimes"]["Claw Trimodal"][s]["time_ms_q75"] - results["regimes"]["Claw Trimodal"][s]["time_ms_median"]) for s in snames]
    axes[2].bar(range(len(snames)), rt_meds, yerr=[rt_lo, rt_hi], capsize=3, color=[colors[s] for s in snames], width=0.55)
    axes[2].set_yscale("log")
    axes[2].set_xticks(range(len(snames)))
    axes[2].set_xticklabels(["Silverman", "Scott", "SJ (STE)", "LSCV"], fontsize=9)
    axes[2].set_ylabel("Median Runtime (ms, IQR, log)")
    axes[2].set_title("C. Selector Runtime Trade-off", fontsize=10.5, fontweight="bold")
    axes[2].grid(True, axis="y", alpha=0.3)

    h1, l1 = axes[1].get_legend_handles_labels()
    fig.legend(h1, l1, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=5, frameon=True, fontsize=8.8)
    fig.suptitle("KDE Bandwidth Selectors Benchmark (Silverman vs Scott vs Sheather-Jones STE vs LSCV)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
