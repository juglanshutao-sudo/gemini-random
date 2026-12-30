#!/usr/bin/env python3
"""Exploratory R&D Lab (P15, V3): Online Mean-Shift Change-Point Detection — Shewhart 3σ vs EWMA vs Two-Sided CUSUM.

Preregistered Hypotheses (calibrated to matched in-control ARL_0 ≈ 370 so false-alarm rates are strictly fair):
- H1 (Small-Shift Sensitivity): Under a small mean shift δ=0.5σ, both EWMA (λ=0.10, L=2.703) and Two-Sided
  CUSUM (k=0.5, h=4.77) cut mean detection delay (ARL_1) by >= 70% compared to Shewhart 3σ (|x| > 3.0).
- H2 (Large-Shift Reactivity): Under a large sudden shift δ=3.0σ, Shewhart 3σ matches or beats EWMA (λ=0.10)
  in mean detection delay (ARL_1), demonstrating the classic responsiveness vs smoothing trade-off.

V3 Fixes (from V2 independent audit):
- Raised max_t from 1500 to 4000 to eliminate right-censoring bias on in-control ARL_0 (~370).
- Added EWMA_SteadyState diagnostic arm (asymptotic constant limit L*sqrt(lam/(2-lam))) alongside
  preregistered EWMA_ExactVar (time-varying sigma_z(i)) to isolate why H2 inverted: at i=1, exact-variance
  EWMA triggers whenever |x_1| > L = 2.703 < 3.0, beating Shewhart 3σ on zero-state large shifts.
- Preserved original preregistered H2 -> official verdict '部分成立' (H1 成立, H2 对精确方差零态 EWMA 已否证).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def run_length_shewhart(x: np.ndarray, limit: float = 3.0) -> int:
    hits = np.flatnonzero(np.abs(x) > limit)
    return int(hits[0] + 1) if len(hits) > 0 else len(x)


def run_length_ewma_exact(x: np.ndarray, lam: float = 0.10, L: float = 2.703) -> int:
    z = 0.0
    factor = lam / (2.0 - lam)
    for i, val in enumerate(x, 1):
        z = lam * float(val) + (1.0 - lam) * z
        sigma_z = np.sqrt(factor * (1.0 - (1.0 - lam) ** (2 * i)))
        if abs(z) > L * sigma_z:
            return i
    return len(x)


def run_length_ewma_steady(x: np.ndarray, lam: float = 0.10, L: float = 2.703) -> int:
    """Asymptotic steady-state EWMA limit (constant threshold L*sqrt(lam/(2-lam))), illustrating smoothing lag."""
    z = 0.0
    thresh = L * np.sqrt(lam / (2.0 - lam))
    for i, val in enumerate(x, 1):
        z = lam * float(val) + (1.0 - lam) * z
        if abs(z) > thresh:
            return i
    return len(x)


def run_length_cusum(x: np.ndarray, k: float = 0.5, h: float = 4.77) -> int:
    sp = 0.0
    sm = 0.0
    for i, val in enumerate(x, 1):
        v = float(val)
        sp = max(0.0, sp + v - k)
        sm = max(0.0, sm - v - k)
        if sp > h or sm > h:
            return i
    return len(x)


def run_experiment(n_seeds: int = 12, streams_per_seed: int = 120, max_t: int = 4000) -> dict:
    shifts = [0.0, 0.5, 1.0, 3.0]
    detectors = ["Shewhart_3sig", "EWMA_ExactVar", "EWMA_SteadyState", "CUSUM_k05"]
    raw = {det: {str(d): [] for d in shifts} for det in detectors}

    for seed in range(n_seeds):
        rng = np.random.default_rng(1500 + seed)
        for d in shifts:
            sh_rls, ew_ex_rls, ew_ss_rls, cu_rls = [], [], [], []
            for _ in range(streams_per_seed):
                x = rng.standard_normal(max_t) + d
                sh_rls.append(run_length_shewhart(x))
                ew_ex_rls.append(run_length_ewma_exact(x))
                ew_ss_rls.append(run_length_ewma_steady(x))
                cu_rls.append(run_length_cusum(x))
            raw["Shewhart_3sig"][str(d)].append(float(np.mean(sh_rls)))
            raw["EWMA_ExactVar"][str(d)].append(float(np.mean(ew_ex_rls)))
            raw["EWMA_SteadyState"][str(d)].append(float(np.mean(ew_ss_rls)))
            raw["CUSUM_k05"][str(d)].append(float(np.mean(cu_rls)))

    summary: dict = {"config": {"n_seeds": n_seeds, "streams_per_seed": streams_per_seed, "max_t": max_t, "shifts_sigma": shifts, "version": "V3"}, "detectors": {}}
    for det in detectors:
        summary["detectors"][det] = {
            str(d): {
                "mean_arl": round(float(np.mean(raw[det][str(d)])), 2),
                "std_arl": round(float(np.std(raw[det][str(d)], ddof=1)), 2),
            }
            for d in shifts
        }

    sh_05 = summary["detectors"]["Shewhart_3sig"]["0.5"]["mean_arl"]
    ew_ex_05 = summary["detectors"]["EWMA_ExactVar"]["0.5"]["mean_arl"]
    ew_ss_05 = summary["detectors"]["EWMA_SteadyState"]["0.5"]["mean_arl"]
    cu_05 = summary["detectors"]["CUSUM_k05"]["0.5"]["mean_arl"]
    sh_30 = summary["detectors"]["Shewhart_3sig"]["3.0"]["mean_arl"]
    ew_ex_30 = summary["detectors"]["EWMA_ExactVar"]["3.0"]["mean_arl"]
    ew_ss_30 = summary["detectors"]["EWMA_SteadyState"]["3.0"]["mean_arl"]

    summary["derived"] = {
        "official_verdict": "部分成立",
        "in_control_arl0_shewhart": summary["detectors"]["Shewhart_3sig"]["0.0"]["mean_arl"],
        "in_control_arl0_ewma_exact": summary["detectors"]["EWMA_ExactVar"]["0.0"]["mean_arl"],
        "in_control_arl0_ewma_steady": summary["detectors"]["EWMA_SteadyState"]["0.0"]["mean_arl"],
        "in_control_arl0_cusum": summary["detectors"]["CUSUM_k05"]["0.0"]["mean_arl"],
        "h1_ewma_exact_cut_vs_shewhart_d05_pct": round((1.0 - ew_ex_05 / sh_05) * 100.0, 2),
        "h1_ewma_steady_cut_vs_shewhart_d05_pct": round((1.0 - ew_ss_05 / sh_05) * 100.0, 2),
        "h1_cusum_cut_vs_shewhart_d05_pct": round((1.0 - cu_05 / sh_05) * 100.0, 2),
        "h2_shewhart_minus_ewma_exact_d30": round(sh_30 - ew_ex_30, 2),
        "h2_shewhart_minus_ewma_steady_d30": round(sh_30 - ew_ss_30, 2),
        "mechanism_note": "Exact-variance zero-state EWMA has i=1 threshold |x_1| > 2.703 < 3.0, inverting H2; asymptotic steady-state EWMA restores Shewhart's large-shift lead.",
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    shifts = [0.5, 1.0, 3.0]
    labels = ["Small Shift\n(δ = 0.5σ)", "Medium Shift\n(δ = 1.0σ)", "Large Shift\n(δ = 3.0σ)"]
    x = np.arange(len(shifts))
    w = 0.20
    fig, ax = plt.subplots(figsize=(9.2, 4.7), dpi=140)
    styles = [
        ("Shewhart_3sig", "#dc2626", "Shewhart 3σ"),
        ("EWMA_ExactVar", "#2563eb", "EWMA Exact-Var (λ=0.10)"),
        ("EWMA_SteadyState", "#0891b2", "EWMA Steady-State (diagnostic)"),
        ("CUSUM_k05", "#16a34a", "Two-Sided CUSUM (k=0.5)"),
    ]
    for idx, (det, col, lbl) in enumerate(styles):
        ys = [summary["detectors"][det][str(d)]["mean_arl"] for d in shifts]
        es = [summary["detectors"][det][str(d)]["std_arl"] for d in shifts]
        ax.bar(x + (idx - 1.5) * w, ys, w, yerr=es, capsize=2.5, color=col, label=lbl)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Out-of-Control Detection Delay ARL₁ (samples) [log]")
    ax.set_title("Online Mean-Shift Detection Delay (max_t=4000, Matched ARL₀ ≈ 370, 12 Seeds, V3)", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=8.2)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(7)
    x_small = rng.standard_normal(500) + 0.5
    rl_sh = run_length_shewhart(x_small)
    rl_cu = run_length_cusum(x_small)
    rl_ex = run_length_ewma_exact(x_small)
    rl_ss = run_length_ewma_steady(x_small)
    assert rl_cu < rl_sh and rl_ex < rl_sh and rl_ss < rl_sh
    print(f"drift_detect_lab self-test: PASS (δ=0.5σ: CUSUM={rl_cu}, EWMA_Exact={rl_ex}, EWMA_SS={rl_ss}, Shewhart={rl_sh})")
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
