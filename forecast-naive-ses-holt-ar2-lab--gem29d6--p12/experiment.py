#!/usr/bin/env python3
"""Exploratory R&D Lab P12 (Batch 29): Univariate Multi-Step Time-Series Forecasting Benchmark (12 Seeds).

Compares 4 univariate forecasters (T_train=100, H=12 forecast horizon, zero leakage):
  - Naive (last-value persistence)
  - SES (Simple Exponential Smoothing, alpha=0.35)
  - Holt (Holt Linear Trend double exponential smoothing, alpha=0.35, beta=0.15)
  - Ridge_AR4 (L2-regularized AR(4) recursive multi-step forecaster)

Regimes:
  - linear_trend: linear drift + AR(1) noise
  - stationary_ar: mean-reverting oscillatory AR(2) process (0.75 y_{t-1} - 0.35 y_{t-2})

Preregistered Hypotheses:
  H1 (Linear Trend): Holt reduces 12-step RMSE by >= 50% vs Naive and beats SES.
  H2 (Stationary AR): Ridge_AR4 achieves lower RMSE than Holt.
  H3 (Universal Dominance): Holt beats Ridge_AR4 on both regimes.
"""
import argparse, json
from pathlib import Path
import numpy as np

SEEDS = list(range(2901, 2913))
T_TRAIN = 100
HORIZON = 12


def gen_series(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    T = T_TRAIN + HORIZON
    y = np.zeros(T)
    if regime == "linear_trend":
        eps = rng.normal(0.0, 0.45, T)
        e = 0.0
        for t in range(T):
            e = 0.3 * e + eps[t]
            y[t] = 10.0 + 0.35 * t + e
    else:
        eps = rng.normal(0.0, 1.0, T)
        for t in range(2, T):
            y[t] = 0.75 * y[t - 1] - 0.35 * y[t - 2] + eps[t]
    return y[:T_TRAIN], y[T_TRAIN:]


def fc_naive(tr: np.ndarray, h: int) -> np.ndarray:
    return np.full(h, tr[-1])


def fc_ses(tr: np.ndarray, h: int, alpha: float = 0.35) -> np.ndarray:
    lvl = tr[0]
    for v in tr[1:]:
        lvl = alpha * v + (1.0 - alpha) * lvl
    return np.full(h, lvl)


def fc_holt(tr: np.ndarray, h: int, alpha: float = 0.35, beta: float = 0.15) -> np.ndarray:
    lvl = tr[0]
    trend = tr[1] - tr[0]
    for v in tr[1:]:
        prev_lvl = lvl
        lvl = alpha * v + (1.0 - alpha) * (lvl + trend)
        trend = beta * (lvl - prev_lvl) + (1.0 - beta) * trend
    return np.array([lvl + (k + 1) * trend for k in range(h)])


def fc_ridge_ar4(tr: np.ndarray, h: int, p: int = 4, lam: float = 2.0) -> np.ndarray:
    # Build lag matrix strictly from train
    n = len(tr) - p
    X = np.ones((n, p + 1))
    for j in range(p):
        X[:, j + 1] = tr[p - 1 - j : len(tr) - 1 - j]
    y = tr[p:]
    reg = np.eye(p + 1) * lam
    reg[0, 0] = 0.0
    w = np.linalg.solve(X.T @ X + reg, X.T @ y)
    hist = list(tr[-p:])
    preds = []
    for _ in range(h):
        feat = np.array([1.0] + [hist[-1 - j] for j in range(p)])
        nxt = float(feat @ w)
        preds.append(nxt)
        hist.append(nxt)
    return np.array(preds)


METHODS = {"Naive": fc_naive, "SES": fc_ses, "Holt": fc_holt, "Ridge_AR4": fc_ridge_ar4}


def run_benchmark(out_dir: Path):
    res = {reg: {m: [] for m in METHODS} for reg in ("linear_trend", "stationary_ar")}
    for seed in SEEDS:
        for reg in ("linear_trend", "stationary_ar"):
            tr, te = gen_series(reg, seed * 17 + (0 if reg == "linear_trend" else 5))
            for name, fn in METHODS.items():
                pred = fn(tr, HORIZON)
                rmse = float(np.sqrt(np.mean((pred - te) ** 2)))
                res[reg][name].append(rmse)

    summary = {
        reg: {
            m: {"rmse_mean": round(float(np.mean(res[reg][m])), 4), "rmse_std": round(float(np.std(res[reg][m], ddof=1)), 4)}
            for m in METHODS
        }
        for reg in ("linear_trend", "stationary_ar")
    }
    red_pct = (1.0 - summary["linear_trend"]["Holt"]["rmse_mean"] / summary["linear_trend"]["Naive"]["rmse_mean"]) * 100.0
    h1 = (red_pct >= 50.0 and summary["linear_trend"]["Holt"]["rmse_mean"] < summary["linear_trend"]["SES"]["rmse_mean"])
    h2 = summary["stationary_ar"]["Ridge_AR4"]["rmse_mean"] < summary["stationary_ar"]["Holt"]["rmse_mean"]
    h3 = (summary["linear_trend"]["Holt"]["rmse_mean"] < summary["linear_trend"]["Ridge_AR4"]["rmse_mean"]
          and summary["stationary_ar"]["Holt"]["rmse_mean"] < summary["stationary_ar"]["Ridge_AR4"]["rmse_mean"])
    passed = sum([h1, h2, h3])
    verdict = "成立 (Supported)" if passed == 3 else ("部分成立 (Partially Supported)" if passed >= 1 else "已否证 (Falsified)")

    payload = {
        "batch_id": "20261230-gem-29d6",
        "project_id": "forecast-naive-ses-holt-ar2-lab--gem29d6--p12",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_holt_trend_reduction_pct": round(red_pct, 2),
            "H1_pass": h1,
            "H2_ar4_vs_holt_stationary": [summary["stationary_ar"]["Ridge_AR4"]["rmse_mean"], summary["stationary_ar"]["Holt"]["rmse_mean"]],
            "H2_pass": h2,
            "H3_holt_dominates_both": h3,
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=140)
    names = list(METHODS.keys())
    colors = ["#64748b", "#f59e0b", "#10b981", "#38bdf8"]
    for ax, reg, title in zip(axes, ("linear_trend", "stationary_ar"), ("Linear Trend (12-step RMSE)", "Stationary AR(2) (12-step RMSE)")):
        means = [summary[reg][m]["rmse_mean"] for m in names]
        stds = [summary[reg][m]["rmse_std"] for m in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_ylabel("Forecast RMSE (lower is better)")
        ax.set_title(title, fontweight="bold")
        top_y = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top_y * 1.18)
        ax.grid(axis="y", alpha=0.25)
        for b, val, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, val + sd + top_y * 0.025, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Multi-Step Time-Series Forecasting Benchmark (12 Seeds, H=12)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P12] Verdict={verdict} | H1={h1} (red={red_pct:.1f}%) H2={h2} H3={h3}")


def self_test():
    tr = np.arange(50, dtype=float)
    assert np.allclose(fc_holt(tr, 5), np.arange(50, 55, dtype=float), atol=1e-6)
    assert np.allclose(fc_naive(tr, 3), [49.0, 49.0, 49.0])
    print("[PASS] P12 forecasting self-test passed (noiseless linear trend exact).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)
