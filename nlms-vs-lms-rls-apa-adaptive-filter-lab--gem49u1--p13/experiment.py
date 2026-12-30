#!/usr/bin/env python3
"""
Batch 49 - P13 (V3): NLMS vs Standard LMS, RLS, and Sign-Error LMS Adaptive Filtering.
12-seed reproducible benchmark (seeds 4901..4912; 3 held-out seeds 4898..4900 for stability-checked tuning).
V3 fixes: expanded non-boundary hyperparameter grids, 3-seed stability-checked tuning,
RLS covariance symmetrization P = 0.5*(P+P.T), real ceiling_censored_count tracking, and crisp +/- dB plot labels.
Note: Despite historical slug tag 'apa', this lab benchmarks Sign-Error LMS (documented transparently).
"""
import argparse
import json
import math
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_stream(T: int, M: int, regime: str, rng: np.random.Generator):
    w_true = rng.standard_normal(M)
    w_true /= np.linalg.norm(w_true)

    if regime == "R1_PowerShift_White":
        x = rng.standard_normal(T + M)
        # Power shift: 4x std (16x power) in middle, 0.3x std (0.09x power) in final third
        x[M + 500: M + 1000] *= 4.0
        x[M + 1000:] *= 0.3
        noise = rng.normal(0.0, 0.05, size=T)
    elif regime == "R2_Colored_AR1":
        rho = 0.92
        u = rng.standard_normal(T + M)
        x = np.zeros(T + M, dtype=np.float64)
        scale = math.sqrt(1.0 - rho * rho)
        for t in range(1, T + M):
            x[t] = rho * x[t - 1] + scale * u[t]
        noise = rng.normal(0.0, 0.05, size=T)
    elif regime == "R3_Impulsive_Noise":
        x = rng.standard_normal(T + M)
        noise = rng.normal(0.0, 0.05, size=T)
        spikes = rng.random(T) < 0.05
        noise[spikes] += rng.choice([-1.0, 1.0], size=int(np.sum(spikes))) * rng.uniform(4.0, 8.0, size=int(np.sum(spikes)))
    else:
        raise ValueError(regime)

    X = np.empty((T, M), dtype=np.float64)
    for t in range(T):
        X[t] = x[t + M - 1: t - 1 if t > 0 else None: -1] if t > 0 else x[M - 1:: -1]
    d = X @ w_true + noise
    return X, d, w_true


def run_nlms(X, d, w_true, mu=0.5, eps=1e-6):
    T, M = X.shape
    w = np.zeros(M, dtype=np.float64)
    msd = np.empty(T, dtype=np.float64)
    censored = False
    for t in range(T):
        xt = X[t]
        e = d[t] - float(np.dot(w, xt))
        denom = float(np.dot(xt, xt)) + eps
        w += (mu / denom) * e * xt
        if not np.all(np.isfinite(w)) or np.linalg.norm(w) > 1e4:
            msd[t:] = 1e4
            censored = True
            return msd, censored
        diff = w - w_true
        msd[t] = float(np.dot(diff, diff))
    return msd, censored


def run_lms(X, d, w_true, mu=0.02):
    T, M = X.shape
    w = np.zeros(M, dtype=np.float64)
    msd = np.empty(T, dtype=np.float64)
    censored = False
    for t in range(T):
        xt = X[t]
        e = d[t] - float(np.dot(w, xt))
        w += mu * e * xt
        if not np.all(np.isfinite(w)) or np.linalg.norm(w) > 1e4:
            msd[t:] = 1e4
            censored = True
            return msd, censored
        diff = w - w_true
        msd[t] = float(np.dot(diff, diff))
    return msd, censored


def run_rls(X, d, w_true, lam=0.99, delta=0.1):
    T, M = X.shape
    w = np.zeros(M, dtype=np.float64)
    P = (1.0 / delta) * np.eye(M, dtype=np.float64)
    msd = np.empty(T, dtype=np.float64)
    censored = False
    for t in range(T):
        xt = X[t]
        Px = P @ xt
        denom = lam + float(np.dot(xt, Px))
        k = Px / denom
        e = d[t] - float(np.dot(w, xt))
        w += k * e
        P = (P - np.outer(k, Px)) / lam
        P = 0.5 * (P + P.T)
        if not np.all(np.isfinite(w)) or np.linalg.norm(w) > 1e4:
            msd[t:] = 1e4
            censored = True
            return msd, censored
        diff = w - w_true
        msd[t] = float(np.dot(diff, diff))
    return msd, censored


def run_sign_lms(X, d, w_true, mu=0.01):
    T, M = X.shape
    w = np.zeros(M, dtype=np.float64)
    msd = np.empty(T, dtype=np.float64)
    censored = False
    for t in range(T):
        xt = X[t]
        e = d[t] - float(np.dot(w, xt))
        sgn = 1.0 if e > 0 else (-1.0 if e < 0 else 0.0)
        denom = float(np.dot(xt, xt)) + 1e-6
        w += (mu / math.sqrt(denom)) * sgn * xt
        diff = w - w_true
        msd[t] = float(np.dot(diff, diff))
    return msd, censored


def msd_to_db(msd_tail):
    val = max(float(np.mean(msd_tail)), 1e-12)
    return 10.0 * math.log10(val)


def tune_params(T=1500, M=16):
    """Tune on 3 held-out seeds (4898..4900) over expanded grids; reject candidates with any divergence."""
    val_seeds = [4898, 4899, 4900]
    grids = {
        "NLMS": (run_nlms, [0.01, 0.03, 0.08, 0.2, 0.4, 0.7]),
        "LMS": (run_lms, [0.0005, 0.001, 0.003, 0.006, 0.012, 0.02]),
        "RLS": (run_rls, [0.97, 0.99, 0.995, 0.998, 0.9995]),
        "Sign-LMS": (run_sign_lms, [0.001, 0.003, 0.006, 0.012, 0.025]),
    }
    tuned = {}
    for r_idx, regime in enumerate(["R1_PowerShift_White", "R2_Colored_AR1", "R3_Impulsive_Noise"]):
        streams = [generate_stream(T, M, regime, np.random.default_rng(s * 10 + r_idx)) for s in val_seeds]
        tuned[regime] = {}
        for m_name, (fn, grid) in grids.items():
            best_score, best_p = float("inf"), grid[0]
            for cand in grid:
                scores = []
                diverged = False
                for X, d, w_true in streams:
                    msd, cens = fn(X, d, w_true, cand)
                    if cens or float(np.max(msd)) > 10.0:
                        diverged = True
                        break
                    scores.append(msd_to_db(msd[-250:]))
                if not diverged and float(np.mean(scores)) < best_score:
                    best_score = float(np.mean(scores))
                    best_p = cand
            tuned[regime][m_name] = best_p
    return tuned


def paired_t_test(a, b):
    d = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(d)
    mean_d = float(np.mean(d))
    std_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (std_d / math.sqrt(n)) if std_d > 0 else (float("inf") if mean_d != 0 else 0.0)
    return mean_d, std_d, t_stat


def run_benchmark(out_dir: pathlib.Path):
    T, M = 1500, 16
    seeds = list(range(4901, 4913))
    regimes = ["R1_PowerShift_White", "R2_Colored_AR1", "R3_Impulsive_Noise"]
    methods = ["NLMS", "LMS", "RLS", "Sign-LMS"]
    tuned = tune_params(T, M)

    raw = {r: {m: {"msd_db": [], "time_ms": [], "censored": 0} for m in methods} for r in regimes}

    for r_idx, regime in enumerate(regimes):
        p = tuned[regime]
        for seed in seeds:
            rng = np.random.default_rng(seed * 100 + r_idx)
            X, d, w_true = generate_stream(T, M, regime, rng)

            for m_name, fn, arg in [
                ("NLMS", run_nlms, p["NLMS"]),
                ("LMS", run_lms, p["LMS"]),
                ("RLS", run_rls, p["RLS"]),
                ("Sign-LMS", run_sign_lms, p["Sign-LMS"]),
            ]:
                t0 = time.perf_counter()
                msd, cens = fn(X, d, w_true, arg)
                t_ms = (time.perf_counter() - t0) * 1000.0
                raw[regime][m_name]["msd_db"].append(msd_to_db(msd[-250:]))
                raw[regime][m_name]["time_ms"].append(t_ms)
                if cens:
                    raw[regime][m_name]["censored"] += 1

    summary = {}
    stats = {}
    for regime in regimes:
        summary[regime] = {}
        for m in methods:
            d = raw[regime][m]
            summary[regime][m] = {
                "mean_msd_db": round(float(np.mean(d["msd_db"])), 2),
                "std_msd_db": round(float(np.std(d["msd_db"], ddof=1)), 2),
                "mean_time_ms": round(float(np.mean(d["time_ms"])), 2),
                "ceiling_censored_count": d["censored"],
            }
        md_lms, _, t_lms = paired_t_test(raw[regime]["NLMS"]["msd_db"], raw[regime]["LMS"]["msd_db"])
        md_rls, _, t_rls = paired_t_test(raw[regime]["NLMS"]["msd_db"], raw[regime]["RLS"]["msd_db"])
        md_sgn, _, t_sgn = paired_t_test(raw[regime]["NLMS"]["msd_db"], raw[regime]["Sign-LMS"]["msd_db"])
        stats[regime] = {
            "nlms_minus_lms_db": round(md_lms, 2),
            "t_nlms_vs_lms": round(t_lms, 3),
            "nlms_beats_lms": abs(t_lms) > 2.201 and md_lms < 0,
            "nlms_minus_rls_db": round(md_rls, 2),
            "t_nlms_vs_rls": round(t_rls, 3),
            "rls_beats_nlms": abs(t_rls) > 2.201 and md_rls > 0,
            "nlms_minus_sign_db": round(md_sgn, 2),
            "t_nlms_vs_sign": round(t_sgn, 3),
            "sign_beats_nlms": abs(t_sgn) > 2.201 and md_sgn > 0,
        }

    r1_ok = stats["R1_PowerShift_White"]["nlms_beats_lms"]
    r2_rls_wins = stats["R2_Colored_AR1"]["rls_beats_nlms"]
    r3_sign_wins = stats["R3_Impulsive_Noise"]["sign_beats_nlms"]

    if r1_ok and not r2_rls_wins and not r3_sign_wins:
        verdict = "成立"
        verdict_en = "SUPPORTED"
    elif r1_ok and (r2_rls_wins or r3_sign_wins):
        verdict = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif stats["R2_Colored_AR1"]["nlms_beats_lms"]:
        verdict = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict = "已否证"
        verdict_en = "REFUTED"

    results = {
        "batch": "20261231-gem-49u1",
        "project": "P13",
        "T": T,
        "M": M,
        "seeds": seeds,
        "tuned_params_seeds4898_4900": tuned,
        "summary": summary,
        "paired_t_tests_df11_tcrit2_201": stats,
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = [
        "R1: Power-Shift White Input",
        "R2: Colored AR(1) (rho=0.92)",
        "R3: Impulsive 5% Outlier Noise",
    ]
    for ax, regime, title in zip(axes, regimes, titles):
        x = np.arange(len(methods))
        vals = [-summary[regime][m]["mean_msd_db"] for m in methods]
        bars = ax.bar(x, vals, color=colors, width=0.62, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, fontsize=9.5)
        ax.set_ylabel("Misalignment Suppression (-MSD dB, higher better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.margins(y=0.18)
        mx = max(max(vals), 1.0)
        for bar, v in zip(bars, vals):
            h = bar.get_height()
            raw_db = -v
            lbl = f"{raw_db:+.1f} dB" if raw_db >= 0 else f"{raw_db:.1f} dB"
            if h >= mx * 0.25:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h * 0.5,
                    lbl,
                    ha="center", va="center",
                    color="white", fontsize=8.8, fontweight="bold"
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    max(h, 0) + mx * 0.04,
                    lbl,
                    ha="center", va="bottom",
                    color="#0f172a", fontsize=8.5, fontweight="bold"
                )
    fig.suptitle(f"NLMS vs LMS, RLS & Sign-LMS Adaptive Filtering (M=16, T=1500, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.8, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    out = pathlib.Path(__file__).resolve().parent
    res = run_benchmark(out)
    print(json.dumps({
        "verdict": res["verdict"],
        "verdict_en": res["verdict_en"],
        "tuned": res["tuned_params_seeds4898_4900"],
        "summary": res["summary"],
        "stats": res["paired_t_tests_df11_tcrit2_201"],
    }, indent=2, ensure_ascii=False))
