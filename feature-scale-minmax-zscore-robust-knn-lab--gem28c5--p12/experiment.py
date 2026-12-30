#!/usr/bin/env python3
"""Exploratory R&D Lab P12 (Batch 28): Feature Scaling Impact on 5-NN Classification (12 Seeds).

Compares 4 feature scaling strategies fitted strictly on training data (no leakage):
  - Raw (unscaled)
  - MinMax ([0, 1] scaling)
  - ZScore (mean / std standardization)
  - RobustIQR (median / IQR scaling)

Regimes (N_train=160, N_test=80, D=4; feature 0 is uninformative 1000x-scale noise, features 1..3 carry signal at scale 1):
  - clean_heteroscale: Clean Gaussian clusters with heterogeneous feature scales.
  - outlier_contaminated: 6% extreme 500x spikes injected into training features.

Preregistered Hypotheses:
  H1 (Heteroscale Recovery): On clean_heteroscale, ZScore and MinMax each beat Raw by >= 15 pp accuracy.
  H2 (Outlier Robustness): On outlier_contaminated, RobustIQR beats MinMax by >= 5 pp accuracy.
  H3 (Clean Superiority): On clean_heteroscale, RobustIQR also strictly outperforms ZScore.
"""
import argparse, json, statistics, sys
from pathlib import Path
import numpy as np

SEEDS = list(range(2801, 2813))


def gen_data(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    n_tr, n_te = 160, 80
    y_tr = rng.integers(0, 2, size=n_tr)
    y_te = rng.integers(0, 2, size=n_te)

    def make_X(y):
        n = len(y)
        X = rng.normal(0.0, 1.0, size=(n, 4))
        X[:, 0] *= 1000.0  # dominant uninformative scale
        shift = np.where(y == 1, 1.15, -1.15)
        X[:, 1] += shift
        X[:, 2] += 0.9 * shift
        X[:, 3] -= 0.8 * shift
        return X

    X_tr = make_X(y_tr)
    X_te = make_X(y_te)
    if regime == "outlier_contaminated":
        n_out = int(0.06 * n_tr)
        idx = rng.choice(n_tr, size=n_out, replace=False)
        for i in idx:
            j = rng.integers(1, 4)
            X_tr[i, j] += rng.choice([-1.0, 1.0]) * 500.0
    return X_tr, y_tr, X_te, y_te


def scale_transform(name: str, X_tr: np.ndarray, X_te: np.ndarray):
    if name == "Raw":
        return X_tr, X_te
    if name == "MinMax":
        lo = np.min(X_tr, axis=0)
        hi = np.max(X_tr, axis=0)
        span = np.where(hi - lo > 1e-12, hi - lo, 1.0)
        return (X_tr - lo) / span, (X_te - lo) / span
    if name == "ZScore":
        mu = np.mean(X_tr, axis=0)
        sd = np.std(X_tr, axis=0)
        sd = np.where(sd > 1e-12, sd, 1.0)
        return (X_tr - mu) / sd, (X_te - mu) / sd
    if name == "RobustIQR":
        med = np.median(X_tr, axis=0)
        q75 = np.percentile(X_tr, 75, axis=0)
        q25 = np.percentile(X_tr, 25, axis=0)
        iqr = np.where(q75 - q25 > 1e-12, q75 - q25, 1.0)
        return (X_tr - med) / iqr, (X_te - med) / iqr
    raise ValueError(name)


def knn5_accuracy(X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray, y_te: np.ndarray) -> float:
    # Pairwise squared Euclidean distance
    d2 = np.sum((X_te[:, None, :] - X_tr[None, :, :]) ** 2, axis=2)
    nn = np.argpartition(d2, 5, axis=1)[:, :5]
    votes = np.sum(y_tr[nn], axis=1)
    preds = (votes >= 3).astype(int)
    return float(np.mean(preds == y_te))


def run_self_test() -> int:
    X_tr, y_tr, X_te, y_te = gen_data("clean_heteroscale", 2801)
    for name in ("Raw", "MinMax", "ZScore", "RobustIQR"):
        Xt, Xe = scale_transform(name, X_tr, X_te)
        acc = knn5_accuracy(Xt, y_tr, Xe, y_te)
        assert 0.0 <= acc <= 1.0 and np.isfinite(Xt).all()
    print("[PASS] P12 feature scaling k-NN self-test passed.")
    return 0


def run_benchmark():
    scalers = ["Raw", "MinMax", "ZScore", "RobustIQR"]
    regimes = ["clean_heteroscale", "outlier_contaminated"]
    summary = {r: {} for r in regimes}
    for r in regimes:
        for sc in scalers:
            accs = []
            for sd in SEEDS:
                X_tr, y_tr, X_te, y_te = gen_data(r, sd)
                Xt, Xe = scale_transform(sc, X_tr, X_te)
                accs.append(knn5_accuracy(Xt, y_tr, Xe, y_te) * 100.0)
            summary[r][sc] = {
                "acc_mean_pct": round(statistics.mean(accs), 2),
                "acc_std_pct": round(statistics.stdev(accs), 2),
            }

    c_raw = summary["clean_heteroscale"]["Raw"]["acc_mean_pct"]
    c_mm = summary["clean_heteroscale"]["MinMax"]["acc_mean_pct"]
    c_zs = summary["clean_heteroscale"]["ZScore"]["acc_mean_pct"]
    c_rq = summary["clean_heteroscale"]["RobustIQR"]["acc_mean_pct"]

    o_mm = summary["outlier_contaminated"]["MinMax"]["acc_mean_pct"]
    o_rq = summary["outlier_contaminated"]["RobustIQR"]["acc_mean_pct"]

    h1 = (c_zs - c_raw >= 15.0) and (c_mm - c_raw >= 15.0)
    h2 = (o_rq - o_mm) >= 5.0
    h3 = c_rq > c_zs

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-28c5",
        "project_id": "feature-scale-minmax-zscore-robust-knn-lab--gem28c5--p12",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_zscore_gain_pp": round(c_zs - c_raw, 2),
            "H1_minmax_gain_pp": round(c_mm - c_raw, 2),
            "H1_pass": h1,
            "H2_robust_minus_minmax_outlier_pp": round(o_rq - o_mm, 2),
            "H2_pass": h2,
            "H3_robust_vs_zscore_clean_pct": [c_rq, c_zs],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, r, title in zip(axes, regimes, ["Clean Heteroscale (1000x Noise Dim)", "Outlier Contaminated (6% 500x Spikes)"]):
        vals = [summary[r][s]["acc_mean_pct"] for s in scalers]
        stds = [summary[r][s]["acc_std_pct"] for s in scalers]
        bars = ax.bar(scalers, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("5-NN Test Accuracy (%)")
        ax.set_ylim(0, 112)
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 2.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Feature Scaling Impact on 5-NN Classification (12 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P12] Verdict={verdict} | H1={h1} (+{c_zs-c_raw:.1f}/+{c_mm-c_raw:.1f}pp) H2={h2} (+{o_rq-o_mm:.1f}pp) H3={h3} ({c_rq:.2f} vs {c_zs:.2f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
