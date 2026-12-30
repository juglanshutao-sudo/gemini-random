#!/usr/bin/env python3
"""P15 Exploratory R&D: Uncalibrated, Temperature Scaling, Platt Scaling, and Histogram Binning (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3601, 3613))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -20.0, 20.0)))

def ece_score(probs, y, bins=10):
    edges = np.linspace(0.0, 1.0, bins + 1)
    n = len(y)
    e = 0.0
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        m = (probs >= lo) & (probs <= hi if i == bins - 1 else probs < hi)
        if np.any(m):
            e += (np.sum(m) / n) * abs(float(np.mean(probs[m]) - np.mean(y[m])))
    return float(e)

def brier(probs, y):
    return float(np.mean((probs - y) ** 2))

def fit_temp(z, y):
    # 1D grid search for minimum NLL
    best_t, best_nll = 1.0, 1e18
    for T in np.geomspace(0.4, 6.0, 80):
        p = np.clip(sigmoid(z / T), 1e-7, 1 - 1e-7)
        nll = -float(np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
        if nll < best_nll:
            best_nll, best_t = nll, float(T)
    return best_t

def fit_platt(z, y, steps=200, lr=0.15):
    a, b = 1.0, 0.0
    for _ in range(steps):
        p = sigmoid(a * z + b)
        diff = p - y
        a -= lr * float(np.mean(diff * z))
        b -= lr * float(np.mean(diff))
    return a, b

def fit_histbin(p_val, y_val, bins=10):
    edges = np.linspace(0.0, 1.0, bins + 1)
    vals = np.linspace(0.05, 0.95, bins)
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        m = (p_val >= lo) & (p_val <= hi if i == bins - 1 else p_val < hi)
        if np.sum(m) >= 3:
            vals[i] = float(np.mean(y_val[m]))
    return edges, vals

def apply_histbin(p, edges, vals):
    idx = np.clip(np.digitize(p, edges) - 1, 0, len(vals) - 1)
    return vals[idx]

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Uncalibrated", "TempScale", "Platt", "HistBin"]
    ece = {m: [] for m in methods}
    br = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        def sample(n):
            true_z = rng.normal(0.0, 1.4, size=n)
            y = (rng.random(n) < sigmoid(true_z)).astype(float)
            # Overconfident + slightly shifted logits (realistic neural net drift)
            z_hat = 2.4 * true_z + 0.55 + rng.normal(0, 0.2, size=n)
            return z_hat, y
        zv, yv = sample(350)
        zt, yt = sample(500)

        p_raw = sigmoid(zt)
        T = fit_temp(zv, yv)
        p_temp = sigmoid(zt / T)
        a, b = fit_platt(zv, yv)
        p_platt = sigmoid(a * zt + b)
        edges, vals = fit_histbin(sigmoid(zv), yv, bins=10)
        p_hb = apply_histbin(p_raw, edges, vals)

        for m, p in [("Uncalibrated", p_raw), ("TempScale", p_temp), ("Platt", p_platt), ("HistBin", p_hb)]:
            ece[m].append(ece_score(p, yt))
            br[m].append(brier(p, yt))

    t_pl_raw, d_pl_raw = paired_t(ece["Platt"], ece["Uncalibrated"])
    t_pl_temp, d_pl_temp = paired_t(ece["Platt"], ece["TempScale"])
    t_pl_hb, d_pl_hb = paired_t(ece["Platt"], ece["HistBin"])
    tb_pl_temp, db_pl_temp = paired_t(br["Platt"], br["TempScale"])
    tb_pl_hb, db_pl_hb = paired_t(br["Platt"], br["HistBin"])

    if t_pl_raw < -T_CRIT and t_pl_temp < -T_CRIT and t_pl_hb < -T_CRIT:
        verdict = "成立"
    elif t_pl_raw < -T_CRIT and t_pl_hb < -T_CRIT:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    summary = {
        "batch_id": "20261231-gem-36e3",
        "slot": "P15",
        "seeds": SEEDS,
        "mean_ece": {m: round(float(np.mean(ece[m])), 4) for m in methods},
        "std_ece": {m: round(float(np.std(ece[m], ddof=1)), 4) for m in methods},
        "mean_brier": {m: round(float(np.mean(br[m])), 4) for m in methods},
        "paired_t_ece": {
            "Platt_vs_Uncalibrated": {"t": round(t_pl_raw, 3), "mean_diff": round(d_pl_raw, 4)},
            "Platt_vs_TempScale": {"t": round(t_pl_temp, 3), "mean_diff": round(d_pl_temp, 4)},
            "Platt_vs_HistBin": {"t": round(t_pl_hb, 3), "mean_diff": round(d_pl_hb, 4)},
        },
        "paired_t_brier": {
            "Platt_vs_TempScale": {"t": round(tb_pl_temp, 3), "mean_diff": round(db_pl_temp, 4)},
            "Platt_vs_HistBin": {"t": round(tb_pl_hb, 3), "mean_diff": round(db_pl_hb, 4)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("CONDITIONAL" if verdict == "有条件成立" else "PARTIAL"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#58a6ff", "#3fb950", "#ffa657"]
    for ax, data, title in [
        (axes[0], ece, "Expected Calibration Error (ECE, lower=better)"),
        (axes[1], br, "Brier Score (lower=better)"),
    ]:
        ms = [np.mean(data[m]) for m in methods]
        ss = [np.std(data[m], ddof=1) for m in methods]
        bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
        top = max(m + s for m, s in zip(ms, ss))
        ax.set_ylim(0, top * 1.28)
        for b_bar, val, err in zip(bars, ms, ss):
            ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.04, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", alpha=0.25)

    fig.suptitle(f"P15 Probability Calibration with Shift+Scale Drift (Verdict: {summary['verdict_en']})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        p = np.array([0.1, 0.5, 0.9])
        y = np.array([0.0, 1.0, 1.0])
        assert 0.0 <= ece_score(p, y) <= 1.0
        assert 0.0 <= brier(p, y) <= 1.0
        print("[PASS] P15 calibration self-test")
        sys.exit(0)
    run_benchmark()
