#!/usr/bin/env python3
"""Exploratory R&D Lab P13 (Batch 27): Robust Linear Regression under Gaussian vs 25% Leverage Outliers.

Compares 4 estimators across 12 random seeds (N=120 points, true y = 2.5x - 1.2):
  - OLS (Ordinary Least Squares)
  - Huber IRLS (delta=1.35, 25 iterations)
  - Theil-Sen (median of all pairwise slopes)
  - RANSAC (300 2-point trials, inlier threshold 0.6)

Preregistered Hypotheses:
  H1 (Clean Gaussian sigma=0.25): OLS achieves lowest slope MAE among all 4 methods.
  H2 (25% High-Leverage Outliers): RANSAC & Theil-Sen both reduce slope MAE by >= 85% compared to OLS.
  H3 (25% High-Leverage Outliers): Huber IRLS also achieves slope MAE < 0.25 under high-leverage X-outliers.
"""
import argparse, json, math, random, statistics, sys
from pathlib import Path

SEEDS = list(range(2701, 2713))
N_PTS = 120
TRUE_M, TRUE_B = 2.5, -1.2


def fit_ols(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    m = num / max(den, 1e-12)
    return m, my - m * mx


def fit_huber(xs, ys, delta=1.35, iters=25):
    m, b = fit_ols(xs, ys)
    for _ in range(iters):
        res = [y - (m * x + b) for x, y in zip(xs, ys)]
        mad = statistics.median(abs(r) for r in res) * 1.4826 + 1e-6
        w = [1.0 if abs(r) <= delta * mad else (delta * mad) / abs(r) for r in res]
        sw = sum(w)
        mx = sum(wi * x for wi, x in zip(w, xs)) / sw
        my = sum(wi * y for wi, y in zip(w, ys)) / sw
        num = sum(wi * (x - mx) * (y - my) for wi, x, y in zip(w, xs, ys))
        den = sum(wi * (x - mx) ** 2 for wi, x in zip(w, xs))
        m = num / max(den, 1e-12)
        b = my - m * mx
    return m, b


def fit_theilsen(xs, ys):
    n = len(xs)
    slopes = []
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[j] - xs[i]
            if abs(dx) > 1e-9:
                slopes.append((ys[j] - ys[i]) / dx)
    m = statistics.median(slopes)
    b = statistics.median(y - m * x for x, y in zip(xs, ys))
    return m, b


def fit_ransac(xs, ys, seed: int, trials=300, thresh=0.6):
    rng = random.Random(seed + 9999)
    n = len(xs)
    best_inliers = []
    for _ in range(trials):
        i, j = rng.sample(range(n), 2)
        if abs(xs[j] - xs[i]) < 1e-9:
            continue
        m = (ys[j] - ys[i]) / (xs[j] - xs[i])
        b = ys[i] - m * xs[i]
        inl = [k for k in range(n) if abs(ys[k] - (m * xs[k] + b)) <= thresh]
        if len(inl) > len(best_inliers):
            best_inliers = inl
    if len(best_inliers) < 2:
        return fit_ols(xs, ys)
    return fit_ols([xs[k] for k in best_inliers], [ys[k] for k in best_inliers])


def gen_data(regime: str, seed: int):
    rng = random.Random(seed)
    xs = [rng.uniform(-4.0, 4.0) for _ in range(N_PTS)]
    ys = [TRUE_M * x + TRUE_B + rng.gauss(0, 0.25) for x in xs]
    if regime == "leverage_outliers":
        # 25% adversarial high-leverage outliers (x pushed to [8, 12], y corrupted negatively)
        n_out = N_PTS // 4
        for i in range(n_out):
            xs[i] = rng.uniform(8.0, 12.0)
            ys[i] = -3.0 * xs[i] + rng.gauss(0, 0.5)
    return xs, ys


def run_self_test() -> int:
    xs = [float(i) for i in range(20)]
    ys = [TRUE_M * x + TRUE_B for x in xs]
    for name, (m, b) in [
        ("OLS", fit_ols(xs, ys)),
        ("Huber", fit_huber(xs, ys)),
        ("TheilSen", fit_theilsen(xs, ys)),
        ("RANSAC", fit_ransac(xs, ys, 1)),
    ]:
        assert abs(m - TRUE_M) < 1e-6 and abs(b - TRUE_B) < 1e-6, f"{name} failed noiseless fit: {m}, {b}"
    print("[PASS] P13 robust regression self-test passed (exact noiseless recovery for all 4 estimators).")
    return 0


def run_benchmark():
    regimes = ["clean_gaussian", "leverage_outliers"]
    methods = ["OLS", "Huber", "TheilSen", "RANSAC"]
    summary = {r: {} for r in regimes}
    for reg in regimes:
        for mname in methods:
            errs = []
            for sd in SEEDS:
                xs, ys = gen_data(reg, sd)
                if mname == "OLS":
                    m, _ = fit_ols(xs, ys)
                elif mname == "Huber":
                    m, _ = fit_huber(xs, ys)
                elif mname == "TheilSen":
                    m, _ = fit_theilsen(xs, ys)
                else:
                    m, _ = fit_ransac(xs, ys, sd)
                errs.append(abs(m - TRUE_M))
            summary[reg][mname] = {
                "slope_mae": round(statistics.mean(errs), 5),
                "slope_std": round(statistics.stdev(errs), 5),
            }

    clean_maes = {k: summary["clean_gaussian"][k]["slope_mae"] for k in methods}
    h1 = clean_maes["OLS"] == min(clean_maes.values())

    ols_out = summary["leverage_outliers"]["OLS"]["slope_mae"]
    ran_out = summary["leverage_outliers"]["RANSAC"]["slope_mae"]
    ts_out = summary["leverage_outliers"]["TheilSen"]["slope_mae"]
    hub_out = summary["leverage_outliers"]["Huber"]["slope_mae"]
    ran_red = (ols_out - ran_out) / ols_out * 100.0
    ts_red = (ols_out - ts_out) / ols_out * 100.0
    h2 = (ran_red >= 85.0) and (ts_red >= 85.0)
    h3 = hub_out < 0.25

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-27b4",
        "project_id": "curve-fit-ols-huber-ransac-theilsen-lab--gem27b4--p13",
        "seeds": SEEDS,
        "n_pts": N_PTS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_ols_best_clean": h1,
            "H2_ransac_red_pct": round(ran_red, 2),
            "H2_theilsen_red_pct": round(ts_red, 2),
            "H2_pass": h2,
            "H3_huber_leverage_mae": hub_out,
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#ef4444", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, reg, title in zip(axes, regimes, ["Clean Gaussian Noise (sigma=0.25)", "25% High-Leverage X-Outliers"]):
        vals = [summary[reg][m]["slope_mae"] for m in methods]
        stds = [summary[reg][m]["slope_std"] for m in methods]
        bars = ax.bar(methods, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Slope MAE |m_hat - 2.5|")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.03, f"{v:.4f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Robust Linear Regression Benchmark (12 Seeds, N=120)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P13] Verdict={verdict} | H1={h1} H2={h2} (RANSAC={ran_red:.1f}%, TS={ts_red:.1f}%) H3={h3} (Huber MAE={hub_out:.3f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
