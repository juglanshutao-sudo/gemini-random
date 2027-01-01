#!/usr/bin/env python3
"""Exploratory R&D (P13 / gem98v4): Temperature Scaling vs Platt Scaling vs Isotonic (PAV) vs Uncalibrated.

Evaluates 4 binary probability calibration methods across 12 reproducible seeds in two regimes:
  1) symmetric_overconfident: true logit scaled by 2.4x (zero bias), small calibration set (n_cal=180)
  2) shifted_asymmetric: true logit scaled by 2.2x + systematic bias (+1.35), larger calibration set (n_cal=500)
Metrics: Expected Calibration Error (ECE, 10 bins), Brier Score, Negative Log-Likelihood (NLL).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}


def paired_t_df11(diffs: list[float]) -> dict[str, float | bool]:
    n = len(diffs)
    assert n == 12
    mean_d = sum(diffs) / n
    var_d = sum((x - mean_d) ** 2 for x in diffs) / (n - 1)
    if var_d <= 1e-18:
        deterministic = abs(mean_d) > 1e-15
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": math.inf if deterministic else 0.0,
            "significant_p05": deterministic,
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def sigmoid(z: np.ndarray) -> np.ndarray:
    z_clip = np.clip(z, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z_clip))


def nll_loss(probs: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(probs, 1e-7, 1.0 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def brier_score(probs: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((probs - y) ** 2))


def ece_10bins(probs: np.ndarray, y: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            acc = float(np.mean(y[mask]))
            conf = float(np.mean(probs[mask]))
            ece += (cnt / n) * abs(acc - conf)
    return float(ece)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    # Golden-section search over T in [0.1, 10.0]
    lo, hi = 0.1, 10.0
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - phi * (hi - lo)
    d = lo + phi * (hi - lo)
    fc = nll_loss(sigmoid(logits / c), y)
    fd = nll_loss(sigmoid(logits / d), y)
    for _ in range(60):
        if fc < fd:
            hi = d
            d = c
            fd = fc
            c = hi - phi * (hi - lo)
            fc = nll_loss(sigmoid(logits / c), y)
        else:
            lo = c
            c = d
            fc = fd
            d = lo + phi * (hi - lo)
            fd = nll_loss(sigmoid(logits / d), y)
    return 0.5 * (lo + hi)


def fit_platt(logits: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    # 2-parameter Newton-Raphson with Armijo backtracking line search & mild L2 reg
    a, b = 0.5, 0.0
    reg = 1e-3
    n = len(y)
    def obj(aa: float, bb: float) -> float:
        return nll_loss(sigmoid(aa * logits + bb), y) + 0.5 * reg * (aa * aa + bb * bb)
    cur_loss = obj(a, b)
    for _ in range(50):
        p = sigmoid(a * logits + b)
        w = np.clip(p * (1.0 - p), 1e-6, 0.25)
        g_a = float(np.sum((p - y) * logits) / n + reg * a)
        g_b = float(np.sum(p - y) / n + reg * b)
        h_aa = float(np.sum(w * logits * logits) / n + reg)
        h_ab = float(np.sum(w * logits) / n)
        h_bb = float(np.sum(w) / n + reg)
        det = h_aa * h_bb - h_ab * h_ab
        if abs(det) < 1e-12:
            break
        da = (h_bb * g_a - h_ab * g_b) / det
        db = (-h_ab * g_a + h_aa * g_b) / det
        step = 1.0
        accepted = False
        while step >= 1e-4:
            na, nb = a - step * da, b - step * db
            nl = obj(na, nb)
            if nl <= cur_loss + 1e-12:
                a, b, cur_loss = na, nb, nl
                accepted = True
                break
            step *= 0.5
        if not accepted or step * (abs(da) + abs(db)) < 1e-7:
            break
    return a, b


def fit_isotonic_pav(scores: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    order = np.argsort(scores)
    xs = scores[order]
    ys = y[order].astype(float)
    # Pool Adjacent Violators
    blocks: list[list[float]] = []  # [sum_y, count, x_min, x_max]
    for xi, yi in zip(xs, ys):
        blocks.append([float(yi), 1.0, float(xi), float(xi)])
        while len(blocks) >= 2 and (blocks[-2][0] / blocks[-2][1]) > (blocks[-1][0] / blocks[-1][1]):
            b2 = blocks.pop()
            b1 = blocks.pop()
            blocks.append([b1[0] + b2[0], b1[1] + b2[1], b1[2], b2[3]])
    knots_x = np.array([0.5 * (b[2] + b[3]) for b in blocks])
    knots_y = np.array([b[0] / b[1] for b in blocks])
    return knots_x, knots_y


def predict_isotonic(scores: np.ndarray, knots_x: np.ndarray, knots_y: np.ndarray) -> np.ndarray:
    return np.clip(np.interp(scores, knots_x, knots_y), 1e-4, 1.0 - 1e-4)


def run_seed(seed: int, regime: str) -> dict[str, dict[str, float]]:
    rng = np.random.default_rng(seed * 41 + (1 if regime == "symmetric_overconfident" else 2))
    n_cal = 180 if regime == "symmetric_overconfident" else 500
    n_test = 1500
    n_tot = n_cal + n_test

    true_z = rng.normal(0.0, 1.6, size=n_tot)
    true_p = sigmoid(true_z)
    y = rng.binomial(1, true_p).astype(float)

    if regime == "symmetric_overconfident":
        raw_z = 2.4 * true_z + rng.normal(0.0, 0.15, size=n_tot)
    else:
        raw_z = 2.2 * true_z + 1.35 + rng.normal(0.0, 0.15, size=n_tot)

    z_cal, y_cal = raw_z[:n_cal], y[:n_cal]
    z_test, y_test = raw_z[n_cal:], y[n_cal:]

    # 1. Uncalibrated
    p_uncal = sigmoid(z_test)

    # 2. Temperature Scaling
    T = fit_temperature(z_cal, y_cal)
    p_temp = sigmoid(z_test / T)

    # 3. Platt Scaling
    a, b = fit_platt(z_cal, y_cal)
    p_platt = sigmoid(a * z_test + b)

    # 4. Isotonic Regression (PAV)
    kx, ky = fit_isotonic_pav(sigmoid(z_cal), y_cal)
    p_iso = predict_isotonic(sigmoid(z_test), kx, ky)

    out = {}
    for name, probs in [
        ("Temperature_Scaling", p_temp),
        ("Platt_Scaling", p_platt),
        ("Isotonic_PAV", p_iso),
        ("Uncalibrated", p_uncal),
    ]:
        out[name] = {
            "ece": ece_10bins(probs, y_test),
            "brier": brier_score(probs, y_test),
            "nll": nll_loss(probs, y_test),
        }
    return out


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["Temperature_Scaling", "Platt_Scaling", "Isotonic_PAV", "Uncalibrated"]
    regimes = ["symmetric_overconfident", "shifted_asymmetric"]
    raw = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        for r in regimes:
            res = run_seed(seed, r)
            for m in methods:
                raw[r][m].append({"seed": seed, **res[m]})

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            rows = raw[r][m]
            summary[r][m] = {
                f"{k}_mean": float(np.mean([x[k] for x in rows])) for k in ("ece", "brier", "nll")
            }
            summary[r][m].update({
                f"{k}_sd": float(np.std([x[k] for x in rows], ddof=1)) for k in ("ece", "brier", "nll")
            })

    tests = {
        "H1_temp_beats_uncal_sym_ece": paired_t_df11([
            raw["symmetric_overconfident"]["Uncalibrated"][i]["ece"] - raw["symmetric_overconfident"]["Temperature_Scaling"][i]["ece"]
            for i in range(len(SEEDS))
        ]),
        "H2_temp_beats_isotonic_sym_nll": paired_t_df11([
            raw["symmetric_overconfident"]["Isotonic_PAV"][i]["nll"] - raw["symmetric_overconfident"]["Temperature_Scaling"][i]["nll"]
            for i in range(len(SEEDS))
        ]),
        "H3_platt_beats_temp_shifted_ece": paired_t_df11([
            raw["shifted_asymmetric"]["Temperature_Scaling"][i]["ece"] - raw["shifted_asymmetric"]["Platt_Scaling"][i]["ece"]
            for i in range(len(SEEDS))
        ]),
        "H4_platt_beats_temp_shifted_nll": paired_t_df11([
            raw["shifted_asymmetric"]["Temperature_Scaling"][i]["nll"] - raw["shifted_asymmetric"]["Platt_Scaling"][i]["nll"]
            for i in range(len(SEEDS))
        ]),
    }

    h1 = tests["H1_temp_beats_uncal_sym_ece"]["significant_p05"] and tests["H1_temp_beats_uncal_sym_ece"]["mean_diff"] > 0
    h2 = tests["H2_temp_beats_isotonic_sym_nll"]["significant_p05"] and tests["H2_temp_beats_isotonic_sym_nll"]["mean_diff"] > 0
    h3 = tests["H3_platt_beats_temp_shifted_ece"]["significant_p05"] and tests["H3_platt_beats_temp_shifted_ece"]["mean_diff"] > 0
    h4 = tests["H4_platt_beats_temp_shifted_nll"]["significant_p05"] and tests["H4_platt_beats_temp_shifted_nll"]["mean_diff"] > 0

    if h1 and h2 and h3 and h4:
        verdict = "有条件成立"  # Conditional superiority by regime (Temp in symmetric small-N, Platt in biased shift)
    elif h1 and h3:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "P13_temperature_vs_platt_isotonic_calibration",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
        "methodological_notes": [
            "symmetric_overconfident uses n_cal=180 while shifted_asymmetric uses n_cal=500; cross-regime comparisons should account for sample size difference.",
            "predict_isotonic applies piecewise linear interpolation between PAV block midpoints rather than step-function lookup."
        ],
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Temp\nScaling", "Platt\nScaling", "Isotonic\n(PAV)", "Uncalibrated"]
    x = np.arange(len(methods))
    w = 0.36

    for idx, (metric, ylabel, title) in enumerate([
        ("ece", "ECE (10 bins, lower is better)", "Expected Calibration Error (ECE)"),
        ("nll", "Negative Log-Likelihood (lower is better)", "Held-Out Test NLL"),
    ]):
        v_sym = [summary["symmetric_overconfident"][m][f"{metric}_mean"] for m in methods]
        e_sym = [summary["symmetric_overconfident"][m][f"{metric}_sd"] for m in methods]
        v_shf = [summary["shifted_asymmetric"][m][f"{metric}_mean"] for m in methods]
        e_shf = [summary["shifted_asymmetric"][m][f"{metric}_sd"] for m in methods]
        axes[idx].bar(x - w / 2, v_sym, w, yerr=e_sym, capsize=3, label="Symmetric Overconfident (n=180)", color="#2563eb", alpha=0.9)
        axes[idx].bar(x + w / 2, v_shf, w, yerr=e_shf, capsize=3, label="Biased Shift (+1.35, n=500)", color="#f97316", alpha=0.9)
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(labels, fontsize=9)
        axes[idx].set_ylabel(ylabel)
        axes[idx].set_title(title)
        axes[idx].legend(frameon=False, fontsize=8.5)
        axes[idx].grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"P13 Probability Calibration Benchmark (12 Seeds, df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P13 DONE: verdict={verdict} | H1_t={tests['H1_temp_beats_uncal_sym_ece']['t_stat']:.2f} H2_t={tests['H2_temp_beats_isotonic_sym_nll']['t_stat']:.2f} H3_t={tests['H3_platt_beats_temp_shifted_ece']['t_stat']:.2f}")


if __name__ == "__main__":
    main()
