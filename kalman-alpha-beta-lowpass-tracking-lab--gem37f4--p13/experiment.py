#!/usr/bin/env python3
"""P13 Exploratory R&D: Raw, EMA-LowPass, Alpha-Beta, and Kalman-CV tracking under measurement noise & maneuvers (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3701, 3713))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def sim_trajectory(rng, T=200, dt=0.1, sigma_z=1.5):
    x = np.zeros(T); v = np.zeros(T)
    v[0] = 2.0
    for k in range(1, T):
        # Smooth acceleration + occasional random process acceleration
        acc = 0.6 * math.sin(0.06 * k) + rng.normal(0, 0.35)
        v[k] = v[k - 1] + acc * dt
        x[k] = x[k - 1] + v[k - 1] * dt + 0.5 * acc * dt * dt
    z = x + rng.normal(0, sigma_z, size=T)
    return x, z

def run_ema(z, alpha=0.25):
    out = np.empty_like(z); out[0] = z[0]
    for k in range(1, len(z)):
        out[k] = alpha * z[k] + (1 - alpha) * out[k - 1]
    return out

def run_alpha_beta(z, dt=0.1, alpha=0.28, beta=0.04):
    x = z[0]; v = 0.0; out = np.empty_like(z); out[0] = x
    for k in range(1, len(z)):
        xp = x + v * dt
        r = z[k] - xp
        x = xp + alpha * r
        v = v + (beta / dt) * r
        out[k] = x
    return out

def run_kalman_cv(z, dt=0.1, sigma_a=0.55, sigma_z=1.5):
    F = np.array([[1.0, dt], [0.0, 1.0]])
    H = np.array([[1.0, 0.0]])
    Q = (sigma_a ** 2) * np.array([[0.25 * dt**4, 0.5 * dt**3], [0.5 * dt**3, dt**2]])
    R = np.array([[sigma_z ** 2]])
    x = np.array([[z[0]], [0.0]])
    P = np.diag([sigma_z**2, 4.0])
    out = np.empty_like(z); out[0] = z[0]
    I = np.eye(2)
    for k in range(1, len(z)):
        x = F @ x
        P = F @ P @ F.T + Q
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        x = x + K @ (np.array([[z[k]]]) - H @ x)
        P = (I - K @ H) @ P
        out[k] = float(x[0, 0])
    return out

def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Raw", "EMA", "Alpha-Beta", "Kalman-CV"]
    errs = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        x_true, z = sim_trajectory(rng)
        errs["Raw"].append(rmse(z, x_true))
        errs["EMA"].append(rmse(run_ema(z), x_true))
        errs["Alpha-Beta"].append(rmse(run_alpha_beta(z), x_true))
        errs["Kalman-CV"].append(rmse(run_kalman_cv(z), x_true))

    t_kf_ab, d_kf_ab = paired_t(errs["Kalman-CV"], errs["Alpha-Beta"])
    t_kf_ema, d_kf_ema = paired_t(errs["Kalman-CV"], errs["EMA"])
    t_ab_ema, d_ab_ema = paired_t(errs["Alpha-Beta"], errs["EMA"])

    if t_kf_ab < -T_CRIT and t_kf_ema < -T_CRIT:
        verdict = "成立"
    elif t_kf_ema < -T_CRIT:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-37f4",
        "slot": "P13",
        "seeds": SEEDS,
        "mean_rmse": {m: round(float(np.mean(errs[m])), 4) for m in methods},
        "std_rmse": {m: round(float(np.std(errs[m], ddof=1)), 4) for m in methods},
        "paired_t": {
            "Kalman_vs_AlphaBeta": {"t": round(t_kf_ab, 3), "mean_diff": round(d_kf_ab, 4)},
            "Kalman_vs_EMA": {"t": round(t_kf_ema, 3), "mean_diff": round(d_kf_ema, 4)},
            "AlphaBeta_vs_EMA": {"t": round(t_ab_ema, 3), "mean_diff": round(d_ab_ema, 4)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("CONDITIONAL" if verdict == "有条件成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7.8, 4.4), dpi=130)
    ms = [np.mean(errs[m]) for m in methods]
    ss = [np.std(errs[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#ffa657", "#58a6ff", "#3fb950"]
    bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
    top = max(m + s for m, s in zip(ms, ss))
    ax.set_ylim(0, top * 1.26)
    for b_bar, val, err in zip(bars, ms, ss):
        ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.035, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Position Tracking RMSE (lower=better)")
    ax.set_title(f"P13 1D Maneuvering Target Tracking (Verdict: {summary['verdict_en']})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        x, z = sim_trajectory(np.random.default_rng(1), T=60)
        for fn in (run_ema, run_alpha_beta, run_kalman_cv):
            out = fn(z)
            assert out.shape == x.shape and np.all(np.isfinite(out))
        print("[PASS] P13 target tracking self-test")
        sys.exit(0)
    run_benchmark()
