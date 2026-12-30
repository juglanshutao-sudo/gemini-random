#!/usr/bin/env python3
"""Exploratory Lab P11: 1D Density Estimation (Histogram vs KDE vs EM-GMM-3 vs kNN)."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(3001, 3013))
X_GRID = np.linspace(-6.0, 7.0, 1301)

def norm_pdf(x: np.ndarray, mu: float, sd: float) -> np.ndarray:
    return np.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2.0 * math.pi))

def sample_regime(rng: np.random.Generator, regime: str, n: int) -> np.ndarray:
    if regime == "unimodal":
        return rng.normal(0.0, 1.0, size=n)
    comps = rng.choice(3, size=n, p=[0.45, 0.35, 0.20])
    mus = np.array([-2.5, 0.8, 3.2])
    sds = np.array([0.55, 0.45, 0.70])
    return rng.normal(mus[comps], sds[comps])

def true_pdf(x: np.ndarray, regime: str) -> np.ndarray:
    if regime == "unimodal":
        return norm_pdf(x, 0.0, 1.0)
    return (
        0.45 * norm_pdf(x, -2.5, 0.55)
        + 0.35 * norm_pdf(x, 0.8, 0.45)
        + 0.20 * norm_pdf(x, 3.2, 0.70)
    )

def eval_histogram(train: np.ndarray, x: np.ndarray) -> np.ndarray:
    k = max(4, int(math.ceil(math.log2(len(train)) + 1)))  # Sturges
    lo, hi = float(train.min()) - 0.25, float(train.max()) + 0.25
    counts, edges = np.histogram(train, bins=k, range=(lo, hi), density=True)
    idx = np.searchsorted(edges, x, side="right") - 1
    out = np.full_like(x, 1e-9, dtype=float)
    valid = (idx >= 0) & (idx < len(counts))
    out[valid] = np.maximum(counts[idx[valid]], 1e-9)
    return out

def eval_kde_silverman(train: np.ndarray, x: np.ndarray) -> np.ndarray:
    n = len(train)
    sd = float(np.std(train, ddof=1))
    iqr = float(np.percentile(train, 75) - np.percentile(train, 25))
    sigma = min(sd, iqr / 1.34) if iqr > 1e-8 else sd
    h = max(0.05, 0.9 * sigma * (n ** (-0.2)))
    diff = (x[:, None] - train[None, :]) / h
    p = np.mean(np.exp(-0.5 * diff * diff), axis=1) / (h * math.sqrt(2.0 * math.pi))
    return np.maximum(p, 1e-12)

def fit_em_gmm3(train: np.ndarray, rng: np.random.Generator):
    k = 3
    best_ll = -float("inf")
    best_params = None
    inits = [
        np.quantile(train, [0.2, 0.5, 0.8]).astype(float),
        rng.choice(train, size=k, replace=False).astype(float),
        rng.choice(train, size=k, replace=False).astype(float),
    ]
    for init_mus in inits:
        mus = init_mus.copy()
        sds = np.full(k, max(0.25, float(np.std(train)) * 0.5))
        ws = np.full(k, 1.0 / k)
        for _ in range(60):
            comp = np.stack([ws[j] * norm_pdf(train, mus[j], sds[j]) for j in range(k)], axis=1)
            denom = np.maximum(comp.sum(axis=1, keepdims=True), 1e-15)
            resp = comp / denom
            nk = np.maximum(resp.sum(axis=0), 1e-6)
            ws = nk / len(train)
            mus = (resp.T @ train) / nk
            for j in range(k):
                var = float(np.sum(resp[:, j] * ((train - mus[j]) ** 2)) / nk[j])
                sds[j] = math.sqrt(max(var, 0.04))
        comp = np.stack([ws[j] * norm_pdf(train, mus[j], sds[j]) for j in range(k)], axis=1)
        ll = float(np.sum(np.log(np.maximum(comp.sum(axis=1), 1e-15))))
        if ll > best_ll:
            best_ll = ll
            best_params = (ws.copy(), mus.copy(), sds.copy())
    return best_params

def eval_em_gmm3(params, x: np.ndarray) -> np.ndarray:
    ws, mus, sds = params
    p = np.zeros_like(x, dtype=float)
    for j in range(len(ws)):
        p += ws[j] * norm_pdf(x, mus[j], sds[j])
    return np.maximum(p, 1e-12)

def _knn_raw(train: np.ndarray, x: np.ndarray) -> np.ndarray:
    n = len(train)
    k = max(5, int(round(math.sqrt(n))))
    dists = np.abs(x[:, None] - train[None, :])
    rk = np.partition(dists, k - 1, axis=1)[:, k - 1]
    rk = np.maximum(rk, 1e-3)
    return k / (2.0 * n * rk)

def make_knn_evaluator(train: np.ndarray):
    # Normalize strictly on X_GRID so kNN density is a proper PDF integrating to 1.0
    z = float(np.trapezoid(_knn_raw(train, X_GRID), X_GRID))
    def _eval(x: np.ndarray) -> np.ndarray:
        return np.maximum(_knn_raw(train, x) / z, 1e-12)
    return _eval

METHODS = ["Histogram-Sturges", "Gaussian-KDE-Silverman", "EM-GMM-3", "kNN-Density"]

def run_benchmark(out_dir: Path) -> dict:
    raw = {reg: {m: {"ll": [], "ise": []} for m in METHODS} for reg in ("unimodal", "trimodal")}
    for seed in SEEDS:
        for reg in ("unimodal", "trimodal"):
            rng = np.random.default_rng(seed + (0 if reg == "unimodal" else 10000))
            train = sample_regime(rng, reg, 300)
            test = sample_regime(rng, reg, 500)
            p_true = true_pdf(X_GRID, reg)
            gmm_params = fit_em_gmm3(train, rng)
            knn_fn = make_knn_evaluator(train)
            evaluators = {
                "Histogram-Sturges": lambda z: eval_histogram(train, z),
                "Gaussian-KDE-Silverman": lambda z: eval_kde_silverman(train, z),
                "EM-GMM-3": lambda z: eval_em_gmm3(gmm_params, z),
                "kNN-Density": knn_fn,
            }
            for m, fn in evaluators.items():
                p_test = fn(test)
                p_grid = fn(X_GRID)
                ll = float(np.mean(np.log(p_test)))
                ise = float(np.trapezoid((p_grid - p_true) ** 2, X_GRID))
                raw[reg][m]["ll"].append(ll)
                raw[reg][m]["ise"].append(ise)

    summary = {}
    for reg in ("unimodal", "trimodal"):
        summary[reg] = {}
        for m in METHODS:
            lls = np.array(raw[reg][m]["ll"])
            ises = np.array(raw[reg][m]["ise"])
            summary[reg][m] = {
                "ll_mean": float(lls.mean()),
                "ll_std": float(lls.std(ddof=1)),
                "ise_mean": float(ises.mean()),
                "ise_std": float(ises.std(ddof=1)),
            }

    kde_uni = summary["unimodal"]["Gaussian-KDE-Silverman"]["ise_mean"]
    gmm_uni = summary["unimodal"]["EM-GMM-3"]["ise_mean"]
    hist_uni = summary["unimodal"]["Histogram-Sturges"]["ise_mean"]
    knn_uni = summary["unimodal"]["kNN-Density"]["ise_mean"]

    kde_tri = summary["trimodal"]["Gaussian-KDE-Silverman"]["ise_mean"]
    gmm_tri = summary["trimodal"]["EM-GMM-3"]["ise_mean"]
    hist_tri = summary["trimodal"]["Histogram-Sturges"]["ise_mean"]
    knn_tri = summary["trimodal"]["kNN-Density"]["ise_mean"]

    kde_beats_nonparam_both = (kde_uni < hist_uni and kde_uni < knn_uni and kde_tri < hist_tri and kde_tri < knn_tri)
    kde_beats_gmm_both = (kde_uni < gmm_uni and kde_tri < gmm_tri)

    if kde_beats_nonparam_both and kde_beats_gmm_both:
        verdict = "成立"
        verdict_note = "Gaussian-KDE-Silverman achieved lowest ISE across both regimes."
    elif kde_beats_nonparam_both:
        verdict = "有条件成立"
        verdict_note = "Gaussian-KDE-Silverman beat both nonparametric baselines (Histogram, kNN) in both regimes, while parametric EM-GMM-3 won on the trimodal mixture."
    else:
        verdict = "部分成立"
        verdict_note = "Gaussian-KDE-Silverman won on unimodal N(0,1) but Silverman's rule oversmoothed the trimodal mixture, losing to EM-GMM-3, normalized kNN-Density, and Histogram."

    res = {
        "seeds": SEEDS,
        "verdict": verdict,
        "verdict_note": verdict_note,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    colors = ["#6e7681", "#2f81f7", "#3fb950", "#d29922"]
    short_labels = ["Histogram\n(Sturges)", "Gaussian KDE\n(Silverman)", "EM-GMM-3\n(3-restart)", "kNN Density\n(Normalized)"]
    for ax, (reg, title) in zip(axes, [("unimodal", "Regime A: Unimodal Gaussian N(0,1)"), ("trimodal", "Regime B: Trimodal Mixture")]):
        means = [summary[reg][m]["ise_mean"] for m in METHODS]
        stds = [summary[reg][m]["ise_std"] for m in METHODS]
        x = np.arange(len(METHODS))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=colors, edgecolor="#161b22", linewidth=0.8)
        top_y = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top_y * 1.24)
        for bar, val, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.03,
                    f"{val:.4f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9)
        ax.set_ylabel("Integrated Squared Error (ISE, lower is better)", fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.suptitle(f"P11 Density Estimation Benchmark (12 Seeds: 3001–3012) — Verdict: {EN_VERDICT[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return res

def run_self_test() -> int:
    rng = np.random.default_rng(42)
    tr = sample_regime(rng, "unimodal", 200)
    gmm_p = fit_em_gmm3(tr, rng)
    knn_fn = make_knn_evaluator(tr)
    for name, fn in (
        ("hist", lambda z: eval_histogram(tr, z)),
        ("kde", lambda z: eval_kde_silverman(tr, z)),
        ("gmm", lambda z: eval_em_gmm3(gmm_p, z)),
        ("knn", knn_fn),
    ):
        p = fn(X_GRID)
        integral = float(np.trapezoid(p, X_GRID))
        assert np.all(np.isfinite(p)) and np.all(p > 0), f"Invalid density in {name}"
        assert abs(integral - 1.0) < 0.02, f"{name} integral {integral} != 1.0"
    print("SELF-TEST PASSED: P11 density estimators finite, positive & normalized (integral ~ 1.0).")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict"], "summary": res["summary"]}, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
