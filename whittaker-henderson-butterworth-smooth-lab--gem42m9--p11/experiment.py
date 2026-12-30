import json, time
from pathlib import Path
import numpy as np
from scipy.linalg import solve_banded
from scipy.signal import butter, filtfilt
from scipy.ndimage import gaussian_filter1d
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def whittaker_smooth(y: np.ndarray, lam: float) -> np.ndarray:
    n = len(y)
    # Build banded (2, 2) matrix for I + lam * D2^T D2
    ab = np.zeros((5, n), dtype=np.float64)
    # Main diagonal (row 2)
    d0 = np.full(n, 6.0)
    d0[0] = d0[-1] = 1.0
    d0[1] = d0[-2] = 5.0
    ab[2, :] = 1.0 + lam * d0
    # First off-diagonal (rows 1 and 3)
    d1 = np.full(n - 1, -4.0)
    d1[0] = d1[-1] = -2.0
    ab[1, 1:] = lam * d1
    ab[3, :-1] = lam * d1
    # Second off-diagonal (rows 0 and 4)
    ab[0, 2:] = lam
    ab[4, :-2] = lam
    return solve_banded((2, 2), ab, y, overwrite_ab=True, overwrite_b=False)

def butterworth_smooth(y: np.ndarray, cutoff: float) -> np.ndarray:
    b, a = butter(3, cutoff, btype="low")
    return filtfilt(b, a, y)

def gaussian_smooth(y: np.ndarray, sigma: float) -> np.ndarray:
    return gaussian_filter1d(y, sigma=sigma, mode="nearest")

def moving_avg_smooth(y: np.ndarray, win: int) -> np.ndarray:
    pad = win // 2
    yp = np.pad(y, pad, mode="edge")
    cs = np.cumsum(np.insert(yp, 0, 0.0))
    return (cs[win:] - cs[:-win]) / win

def make_signal(regime: str, seed: int, n: int = 400):
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 1.0, n)
    if regime == "peaks":
        clean = (
            1.8 * np.exp(-0.5 * ((x - 0.18) / 0.018) ** 2)
            + 2.4 * np.exp(-0.5 * ((x - 0.44) / 0.014) ** 2)
            + 1.5 * np.exp(-0.5 * ((x - 0.68) / 0.022) ** 2)
            + 2.1 * np.exp(-0.5 * ((x - 0.86) / 0.012) ** 2)
            + 0.25 * np.sin(2.0 * np.pi * x)
        )
    else:
        clean = np.where(x < 0.25, 0.2, np.where(x < 0.55, 1.6, np.where(x < 0.78, -0.5, 1.1)))
    noisy = clean + rng.normal(0.0, 0.18, size=n)
    return clean, noisy

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 6), "std_diff": round(sd, 6), "t_stat": round(t, 4)}

def run_self_test():
    x = np.linspace(0, 10, 80)
    y_lin = 2.5 * x - 1.3
    assert np.max(np.abs(whittaker_smooth(y_lin, 100.0) - y_lin)) < 1e-10
    # Cross-check against explicit dense matrix
    n = 30
    D2 = np.diff(np.eye(n), n=2, axis=0)
    y = np.sin(np.linspace(0, 4, n))
    dense = np.linalg.solve(np.eye(n) + 15.0 * (D2.T @ D2), y)
    assert np.max(np.abs(whittaker_smooth(y, 15.0) - dense)) < 1e-11

def calibrate_hyperparams(regime: str, cal_seeds):
    # Held-out calibration seeds (zero leakage to test seeds)
    grids = {
        "Whittaker_PLS": ("lam", [1.0, 2.0, 4.0, 8.0, 12.0, 18.0, 30.0, 50.0]),
        "Butterworth_FFT": ("cutoff", [0.05, 0.065, 0.08, 0.10, 0.12, 0.15, 0.18, 0.22]),
        "Gaussian_Kernel": ("sigma", [0.8, 1.1, 1.4, 1.8, 2.2, 2.8, 3.5]),
        "Moving_Average": ("win", [3, 5, 7, 9, 11, 13]),
    }
    fns = {
        "Whittaker_PLS": whittaker_smooth,
        "Butterworth_FFT": butterworth_smooth,
        "Gaussian_Kernel": gaussian_smooth,
        "Moving_Average": moving_avg_smooth,
    }
    data = [make_signal(regime, s) for s in cal_seeds]
    best = {}
    for m, (pname, vals) in grids.items():
        best_v, best_rmse = None, float("inf")
        for v in vals:
            rmses = [float(np.sqrt(np.mean((fns[m](ny, v) - cl) ** 2))) for cl, ny in data]
            mean_r = float(np.mean(rmses))
            if mean_r < best_rmse:
                best_rmse, best_v = mean_r, v
        best[m] = {"param": pname, "value": best_v, "cal_rmse": round(best_rmse, 5)}
    return best

def main():
    run_self_test()
    cal_seeds = list(range(4101, 4107))
    test_seeds = list(range(4201, 4213))
    fns = {
        "Whittaker_PLS": whittaker_smooth,
        "Butterworth_FFT": butterworth_smooth,
        "Gaussian_Kernel": gaussian_smooth,
        "Moving_Average": moving_avg_smooth,
    }
    methods = list(fns.keys())
    out = {
        "experiment": "whittaker_henderson_vs_smoothers_v3_heldout_tuned",
        "calibration_seeds": cal_seeds,
        "seeds": test_seeds,
        "t_crit_df11": T_CRIT_DF11,
        "regimes": {},
    }
    for regime in ["peaks", "steps"]:
        best_hp = calibrate_hyperparams(regime, cal_seeds)
        rmses = {m: [] for m in methods}
        times_ms = {m: [] for m in methods}
        for s in test_seeds:
            clean, noisy = make_signal(regime, s)
            for m in methods:
                hp = best_hp[m]["value"]
                t0 = time.perf_counter()
                yh = fns[m](noisy, hp)
                times_ms[m].append((time.perf_counter() - t0) * 1000.0)
                rmses[m].append(float(np.sqrt(np.mean((yh - clean) ** 2))))
        summary = {
            m: {
                "tuned_param": f"{best_hp[m]['param']}={best_hp[m]['value']}",
                "mean_rmse": round(float(np.mean(rmses[m])), 5),
                "std_rmse": round(float(np.std(rmses[m], ddof=1)), 5),
                "mean_ms": round(float(np.mean(times_ms[m])), 4),
            }
            for m in methods
        }
        tests = {b: paired_t(rmses["Whittaker_PLS"], rmses[b]) for b in methods if b != "Whittaker_PLS"}
        out["regimes"][regime] = {
            "calibrated_hyperparams": best_hp,
            "summary": summary,
            "paired_t_whittaker_minus_baseline": tests,
            "per_seed_rmse": {m: [round(x, 6) for x in rmses[m]] for m in methods},
        }

    p_tests = out["regimes"]["peaks"]["paired_t_whittaker_minus_baseline"]
    s_tests = out["regimes"]["steps"]["paired_t_whittaker_minus_baseline"]
    p_wins = sum(1 for b in p_tests if p_tests[b]["t_stat"] < -T_CRIT_DF11)
    s_wins = sum(1 for b in s_tests if s_tests[b]["t_stat"] < -T_CRIT_DF11)
    if p_wins == 3 and s_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif p_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif p_wins >= 1 or s_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"With fair held-out calibration (6 cal seeds -> 12 test seeds), Whittaker wins {p_wins}/3 baselines on peaks "
        f"(vs Butterworth t={p_tests['Butterworth_FFT']['t_stat']}, Gaussian t={p_tests['Gaussian_Kernel']['t_stat']}, "
        f"MovingAvg t={p_tests['Moving_Average']['t_stat']}) and {s_wins}/3 on steps."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Whittaker\nPLS", "Butterworth\nFFT", "Gaussian\nKernel", "Moving\nAvg"]
    for ax, reg, title in zip(axes, ["peaks", "steps"], ["Spectroscopic Peaks (Held-Out Tuned)", "Step Discontinuities (Held-Out Tuned)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_rmse"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_rmse"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("RMSE (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        ax.set_ylim(0, max(means) * 1.25)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, v + max(stds) + 0.002, f"{v:.4f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P11 V3: Whittaker-Henderson vs Tuned Smoothers (12 Test Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P11 V3] Verdict={verdict} ({verdict_zh}) | peaks wins={p_wins}/3 | steps wins={s_wins}/3")
    for reg in ["peaks", "steps"]:
        print(" ", reg, {m: out["regimes"][reg]["summary"][m]["mean_rmse"] for m in methods})
        print("   t:", {b: out["regimes"][reg]["paired_t_whittaker_minus_baseline"][b]["t_stat"] for b in out["regimes"][reg]["paired_t_whittaker_minus_baseline"]})

if __name__ == "__main__":
    main()
