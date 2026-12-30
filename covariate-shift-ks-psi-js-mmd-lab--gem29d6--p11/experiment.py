#!/usr/bin/env python3
"""Exploratory R&D Lab P11 (Batch 29): Two-Sample Covariate Shift Detection Benchmark (12 Seeds).

Compares 4 univariate two-sample drift detectors (calibrated at alpha=0.05 via Monte Carlo null):
  - KS (Kolmogorov-Smirnov max CDF gap)
  - PSI (Population Stability Index on 10 reference quantile bins)
  - JS (Jensen-Shannon divergence on 10 reference quantile bins)
  - RBF_MMD (Unbiased Gaussian RBF Maximum Mean Discrepancy)

Regimes (n_ref=220, n_test=220, 40 trials per seed x 12 seeds):
  - mean_shift: N(0.32, 1) vs N(0, 1)
  - bimodal_shape: 0.5*N(-1.05, 0.45^2) + 0.5*N(1.05, 0.45^2) vs N(0, 1)

Preregistered Hypotheses:
  H1 (Mean Shift): KS and RBF_MMD achieve detection power >= 0.80 at alpha=0.05.
  H2 (Bimodal Shape Shift): RBF_MMD and JS outperform KS by >= 0.10 power.
  H3 (Runtime): RBF_MMD is faster than KS per two-sample test.
"""
import argparse, json, math, time
from pathlib import Path
import numpy as np

SEEDS = list(range(2901, 2913))
N_SAMP = 220
N_TRIALS = 40


def stat_ks(x: np.ndarray, y: np.ndarray) -> float:
    xs = np.sort(x)
    ys = np.sort(y)
    all_v = np.concatenate([xs, ys])
    cdf_x = np.searchsorted(xs, all_v, side="right") / len(xs)
    cdf_y = np.searchsorted(ys, all_v, side="right") / len(ys)
    return float(np.max(np.abs(cdf_x - cdf_y)))


def _bin_probs(ref: np.ndarray, test: np.ndarray, n_bins: int = 10):
    edges = np.quantile(ref, np.linspace(0, 1, n_bins + 1))
    edges[0] = -np.inf
    edges[-1] = np.inf
    edges = np.unique(edges)
    p = np.histogram(ref, bins=edges)[0].astype(float)
    q = np.histogram(test, bins=edges)[0].astype(float)
    eps = 1e-6
    p = (p + eps) / (p.sum() + eps * len(p))
    q = (q + eps) / (q.sum() + eps * len(q))
    return p, q


def stat_psi(x: np.ndarray, y: np.ndarray) -> float:
    p, q = _bin_probs(x, y)
    return float(np.sum((q - p) * np.log(q / p)))


def stat_js(x: np.ndarray, y: np.ndarray) -> float:
    p, q = _bin_probs(x, y)
    m = 0.5 * (p + q)
    return float(0.5 * np.sum(p * np.log(p / m)) + 0.5 * np.sum(q * np.log(q / m)))


def stat_mmd(x: np.ndarray, y: np.ndarray) -> float:
    # Unbiased RBF MMD^2 with fixed unit-scale bandwidth sigma=1.0
    inv2s2 = 0.5
    xx = np.exp(-inv2s2 * (x[:, None] - x[None, :]) ** 2)
    yy = np.exp(-inv2s2 * (y[:, None] - y[None, :]) ** 2)
    xy = np.exp(-inv2s2 * (x[:, None] - y[None, :]) ** 2)
    nx, ny = len(x), len(y)
    kxx = (xx.sum() - nx) / (nx * (nx - 1))
    kyy = (yy.sum() - ny) / (ny * (ny - 1))
    kxy = xy.mean()
    return float(kxx + kyy - 2.0 * kxy)


DETECTORS = {"KS": stat_ks, "PSI": stat_psi, "JS": stat_js, "RBF_MMD": stat_mmd}


def calibrate_null_thresholds(seed: int, n_null: int = 160):
    rng = np.random.default_rng(seed + 10000)
    vals = {name: [] for name in DETECTORS}
    for _ in range(n_null):
        a = rng.normal(0.0, 1.0, N_SAMP)
        b = rng.normal(0.0, 1.0, N_SAMP)
        for name, fn in DETECTORS.items():
            vals[name].append(fn(a, b))
    return {name: float(np.quantile(v, 0.95)) for name, v in vals.items()}


def sample_regime(regime: str, rng: np.random.Generator):
    ref = rng.normal(0.0, 1.0, N_SAMP)
    if regime == "mean_shift":
        test = rng.normal(0.32, 1.0, N_SAMP)
    else:
        signs = rng.choice([-1.0, 1.0], size=N_SAMP)
        test = signs * 1.05 + rng.normal(0.0, 0.45, N_SAMP)
    return ref, test


def run_benchmark(out_dir: Path):
    res = {reg: {m: {"power": [], "time_ms": []} for m in DETECTORS} for reg in ("mean_shift", "bimodal_shape")}
    for seed in SEEDS:
        thresh = calibrate_null_thresholds(seed)
        for reg in ("mean_shift", "bimodal_shape"):
            rng = np.random.default_rng(seed * 31 + (0 if reg == "mean_shift" else 7))
            hits = {m: 0 for m in DETECTORS}
            times = {m: 0.0 for m in DETECTORS}
            for _ in range(N_TRIALS):
                ref, test = sample_regime(reg, rng)
                for name, fn in DETECTORS.items():
                    t0 = time.perf_counter()
                    val = fn(ref, test)
                    times[name] += (time.perf_counter() - t0) * 1000.0
                    if val > thresh[name]:
                        hits[name] += 1
            for name in DETECTORS:
                res[reg][name]["power"].append(hits[name] / N_TRIALS)
                res[reg][name]["time_ms"].append(times[name] / N_TRIALS)

    summary = {}
    for reg in ("mean_shift", "bimodal_shape"):
        summary[reg] = {
            m: {
                "power_mean": round(float(np.mean(res[reg][m]["power"])), 4),
                "power_std": round(float(np.std(res[reg][m]["power"], ddof=1)), 4),
                "time_ms_mean": round(float(np.mean(res[reg][m]["time_ms"])), 4),
            }
            for m in DETECTORS
        }

    h1 = (summary["mean_shift"]["KS"]["power_mean"] >= 0.80 and summary["mean_shift"]["RBF_MMD"]["power_mean"] >= 0.80)
    h2 = ((summary["bimodal_shape"]["RBF_MMD"]["power_mean"] - summary["bimodal_shape"]["KS"]["power_mean"] >= 0.10)
          and (summary["bimodal_shape"]["JS"]["power_mean"] - summary["bimodal_shape"]["KS"]["power_mean"] >= 0.10))
    h3 = summary["mean_shift"]["RBF_MMD"]["time_ms_mean"] < summary["mean_shift"]["KS"]["time_ms_mean"]
    passed = sum([h1, h2, h3])
    verdict = "成立 (Supported)" if passed == 3 else ("部分成立 (Partially Supported)" if passed >= 1 else "已否证 (Falsified)")

    payload = {
        "batch_id": "20261230-gem-29d6",
        "project_id": "covariate-shift-ks-psi-js-mmd-lab--gem29d6--p11",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_mean_shift_ks_mmd": [summary["mean_shift"]["KS"]["power_mean"], summary["mean_shift"]["RBF_MMD"]["power_mean"]],
            "H1_pass": h1,
            "H2_bimodal_mmd_js_ks": [summary["bimodal_shape"]["RBF_MMD"]["power_mean"], summary["bimodal_shape"]["JS"]["power_mean"], summary["bimodal_shape"]["KS"]["power_mean"]],
            "H2_pass": h2,
            "H3_mmd_vs_ks_ms": [summary["mean_shift"]["RBF_MMD"]["time_ms_mean"], summary["mean_shift"]["KS"]["time_ms_mean"]],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=140)
    names = list(DETECTORS.keys())
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    for ax, reg, title in zip(axes, ("mean_shift", "bimodal_shape"), ("Mean Shift N(0.32, 1) Power", "Bimodal Shape Shift Power")):
        means = [summary[reg][m]["power_mean"] * 100 for m in names]
        stds = [summary[reg][m]["power_std"] * 100 for m in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_ylim(0, 122)
        ax.set_ylabel("Detection Power at alpha=0.05 (%)")
        ax.set_title(title, fontweight="bold")
        ax.grid(axis="y", alpha=0.25)
        for b, val, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, val + sd + 2.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Two-Sample Covariate Shift Detection Benchmark (12 Seeds)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P11] Verdict={verdict} | H1={h1} H2={h2} H3={h3}")


def self_test():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, 100)
    y_same = x.copy()
    y_far = rng.normal(5, 1, 100)
    assert stat_ks(x, y_same) == 0.0 and stat_ks(x, y_far) > 0.9
    assert stat_psi(x, y_same) < 1e-9 and stat_psi(x, y_far) > 1.0
    assert stat_js(x, y_same) < 1e-9 and stat_js(x, y_far) > 0.3
    assert stat_mmd(x, y_far) > 0.5
    print("[PASS] P11 covariate shift self-test passed.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)
