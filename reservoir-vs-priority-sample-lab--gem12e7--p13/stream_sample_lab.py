#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Weighted Streaming Sampling — A-Res (Efraimidis-Spirakis) vs Priority Sampling (HT) vs Offline PPS vs Uniform Reservoir.

Preregistered Hypotheses:
- H1 (Heavy-Tail Inclusion Accuracy): On heavy-tailed Zipfian streams (N=5000, k=100, s=1.15), single-pass
  O(N log k) A-Res weighted reservoir sampling matches exact offline weighted sampling-without-replacement
  within <= 0.03 top-decile inclusion share error, whereas Uniform Algorithm R under-samples the top-10%
  heavy items by >= 40 percentage points.
- H2 (Total-Estimation Variance Reduction): For a weight-correlated target y_i = 2.0*w_i + noise,
  PPS / weighted sampling cuts mean-squared error (MSE) of population-total estimation by >= 60% compared
  to Uniform Reservoir sampling at equal sample size k=100.
"""
from __future__ import annotations

import argparse
import heapq
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def sample_uniform_reservoir(n: int, k: int, rng: np.random.Generator) -> np.ndarray:
    res = list(range(k))
    for i in range(k, n):
        j = int(rng.integers(0, i + 1))
        if j < k:
            res[j] = i
    return np.array(res, dtype=int)


def sample_ares_weighted(weights: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """Efraimidis-Spirakis Algorithm A-Res: key = U^(1/w_i), keep top-k keys in min-heap."""
    heap: list[tuple[float, int]] = []
    for i, w in enumerate(weights):
        u = max(1e-15, float(rng.random()))
        key = u ** (1.0 / float(w))
        if len(heap) < k:
            heapq.heappush(heap, (key, i))
        elif key > heap[0][0]:
            heapq.heapreplace(heap, (key, i))
    return np.array([idx for _, idx in heap], dtype=int)


def sample_priority_ht(weights: np.ndarray, y: np.ndarray, k: int, rng: np.random.Generator) -> tuple[np.ndarray, float]:
    """Duffield-Lund-Thorup (2007) Priority Sampling with exact unbiased Threshold Horvitz-Thompson estimator.

    Each item receives priority q_i = w_i / U_i (U_i ~ Uniform(0,1)).
    Keep the top k+1 priorities; let tau be the (k+1)-th largest priority.
    Then for each item i in the top-k sample S, conditional on tau, inclusion probability is min(1, w_i / tau),
    yielding the exact unbiased total estimator: sum_{i in S} y_i / min(1, w_i / tau) = sum_{i in S} y_i * max(1, tau / w_i).
    """
    heap: list[tuple[float, int]] = []
    for i, w in enumerate(weights):
        u = max(1e-15, float(rng.random()))
        prio = float(w) / u
        if len(heap) < k + 1:
            heapq.heappush(heap, (prio, i))
        elif prio > heap[0][0]:
            heapq.heapreplace(heap, (prio, i))
    tau, _ = heapq.heappop(heap)  # (k+1)-th largest priority is the threshold
    idx = np.array([i for _, i in heap], dtype=int)
    inv_prob = np.maximum(1.0, tau / weights[idx])
    est = float(np.sum(y[idx] * inv_prob))
    return idx, est


def sample_offline_pps_wor(weights: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    probs = weights / weights.sum()
    return rng.choice(len(weights), size=k, replace=False, p=probs)


def estimate_total_uniform(y: np.ndarray, idx: np.ndarray, n: int) -> float:
    return float(n * np.mean(y[idx]))


def estimate_total_weighted_hh(y: np.ndarray, weights: np.ndarray, idx: np.ndarray) -> float:
    """Hansen-Hurwitz WR estimator (1/k) * sum(y_i / p_i) — biased under WOR when k*p_i > 1."""
    p = weights / weights.sum()
    return float(np.mean(y[idx] / p[idx]))


def run_experiment(n_seeds: int = 12, trials_per_seed: int = 40) -> dict:
    n, k = 5000, 100
    methods = ["Uniform_Reservoir", "A_Res_Weighted", "Offline_PPS_WOR", "Priority_HT_Unbiased"]
    top_decile_cutoff = n // 10  # indices 0..499 are heaviest 10% under Zipf

    raw_top_share = {m: [] for m in methods}
    raw_rel_rmse = {m: [] for m in methods}
    raw_rel_bias = {m: [] for m in methods}

    for seed in range(n_seeds):
        rng_data = np.random.default_rng(121300 + seed)
        ranks = np.arange(1, n + 1, dtype=float)
        weights = 1.0 / (ranks ** 1.15)
        y = 2.0 * weights + rng_data.normal(0.0, 0.002, n)
        true_total = float(y.sum())

        for m_idx, m in enumerate(methods):
            rng_m = np.random.default_rng(221300 + seed * 20 + m_idx)
            shares = []
            rel_errs = []
            for _ in range(trials_per_seed):
                if m == "Uniform_Reservoir":
                    idx = sample_uniform_reservoir(n, k, rng_m)
                    est = estimate_total_uniform(y, idx, n)
                elif m == "A_Res_Weighted":
                    idx = sample_ares_weighted(weights, k, rng_m)
                    est = estimate_total_weighted_hh(y, weights, idx)
                elif m == "Offline_PPS_WOR":
                    idx = sample_offline_pps_wor(weights, k, rng_m)
                    est = estimate_total_weighted_hh(y, weights, idx)
                else:
                    idx, est = sample_priority_ht(weights, y, k, rng_m)
                shares.append(float(np.mean(idx < top_decile_cutoff)))
                rel_errs.append((est - true_total) / true_total)
            raw_top_share[m].append(float(np.mean(shares)))
            raw_rel_rmse[m].append(float(np.sqrt(np.mean(np.square(rel_errs)))))
            raw_rel_bias[m].append(float(np.mean(rel_errs)))

    summary: dict = {"config": {"n_seeds": n_seeds, "trials_per_seed": trials_per_seed, "N": n, "k": k, "zipf_s": 1.15}, "methods": {}}
    for m in methods:
        mse_vals = [r * r for r in raw_rel_rmse[m]]
        summary["methods"][m] = {
            "mean_top10_share": round(float(np.mean(raw_top_share[m])), 4),
            "std_top10_share": round(float(np.std(raw_top_share[m], ddof=1)), 4),
            "mean_rel_rmse": round(float(np.mean(raw_rel_rmse[m])), 4),
            "mean_rel_bias": round(float(np.mean(raw_rel_bias[m])), 4),
            "mean_rel_mse": float(f"{float(np.mean(mse_vals)):.4e}"),
        }

    sh_ares = summary["methods"]["A_Res_Weighted"]["mean_top10_share"]
    sh_off = summary["methods"]["Offline_PPS_WOR"]["mean_top10_share"]
    sh_uni = summary["methods"]["Uniform_Reservoir"]["mean_top10_share"]
    mse_ares = summary["methods"]["A_Res_Weighted"]["mean_rel_mse"]
    mse_pht = summary["methods"]["Priority_HT_Unbiased"]["mean_rel_mse"]
    mse_uni = summary["methods"]["Uniform_Reservoir"]["mean_rel_mse"]

    summary["derived"] = {
        "h1_ares_vs_offline_top10_abs_diff": round(abs(sh_ares - sh_off), 4),
        "h1_offline_minus_uniform_top10_pp": round((sh_off - sh_uni) * 100.0, 2),
        "h2_ares_hh_mse_cut_vs_uniform_pct": round((1.0 - mse_ares / max(1e-18, mse_uni)) * 100.0, 2),
        "h2_priority_ht_mse_cut_vs_uniform_pct": round((1.0 - mse_pht / max(1e-18, mse_uni)) * 100.0, 2),
        "diag_ares_hh_rel_bias_pct": round(summary["methods"]["A_Res_Weighted"]["mean_rel_bias"] * 100.0, 2),
        "diag_priority_ht_rel_bias_pct": round(summary["methods"]["Priority_HT_Unbiased"]["mean_rel_bias"] * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    methods = ["Uniform_Reservoir", "A_Res_Weighted", "Offline_PPS_WOR", "Priority_HT_Unbiased"]
    labels = ["Uniform\nReservoir", "A-Res\n(HH est.)", "Offline PPS\n(HH est.)", "Priority\n(HT unbiased)"]
    cols = ["#dc2626", "#2563eb", "#16a34a", "#9333ea"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=140)

    sh = [summary["methods"][m]["mean_top10_share"] * 100.0 for m in methods]
    she = [summary["methods"][m]["std_top10_share"] * 100.0 for m in methods]
    bars1 = ax1.bar(labels, sh, yerr=she, capsize=3.5, color=cols)
    for b, y, e in zip(bars1, sh, she):
        ax1.text(b.get_x() + b.get_width() / 2.0, y + e + 2.0, f"{y:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_ylabel("Top-10% Heavy Items Share in Sample (%)")
    ax1.set_title("Heavy-Tail Inclusion Parity (N=5000, k=100)", fontsize=10.2, fontweight="bold")
    ax1.set_ylim(0, 108)
    ax1.grid(True, axis="y", alpha=0.25)

    rmse = [summary["methods"][m]["mean_rel_rmse"] * 100.0 for m in methods]
    bias = [summary["methods"][m]["mean_rel_bias"] * 100.0 for m in methods]
    bars2 = ax2.bar(labels, rmse, color=cols)
    max_r = max(rmse)
    for b, r, bi in zip(bars2, rmse, bias):
        ax2.text(b.get_x() + b.get_width() / 2.0, r + max_r * 0.03, f"RMSE {r:.1f}%\n(bias {bi:+.1f}%)", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax2.set_ylim(0, max_r * 1.28)
    ax2.set_ylabel("Population Total Relative RMSE (%)")
    ax2.set_title("Total Estimation Error & Estimator Bias", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Weighted Streaming Sampling: A-Res (HH) vs Priority Sampling (Unbiased HT) vs Uniform (12 Seeds)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(0)
    w = 1.0 / (np.arange(1, 1001, dtype=float) ** 1.15)
    y = 2.0 * w + 0.001
    ia = sample_ares_weighted(w, 50, rng)
    iu = sample_uniform_reservoir(1000, 50, rng)
    ip, est_p = sample_priority_ht(w, y, 50, rng)
    assert len(set(ia)) == 50 and len(set(ip)) == 50 and np.mean(ia < 100) > np.mean(iu < 100) + 0.3
    assert abs(est_p - y.sum()) / y.sum() < 0.25
    print(f"stream_sample_lab self-test: PASS (top-10% share: A-Res={np.mean(ia<100):.2f}, Priority={np.mean(ip<100):.2f} vs Uniform={np.mean(iu<100):.2f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
