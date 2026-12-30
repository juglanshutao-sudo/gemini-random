#!/usr/bin/env python3
"""
P12 Exploratory R&D Lab: Streaming Concept Drift Detection (Fixed-Window-Z, CUSUM, Page-Hinkley, ADWIN-Adaptive)
Evaluates Detection Delay & False Alarm Rate on Abrupt Mean-Shift vs Gradual Linear-Ramp streams across 12 seeds (3201..3212).
"""
import argparse
import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3201, 3213))
T_CRIT_11 = 2.201
N_STREAMS_PER_SEED = 25


def detect_fixed_window_z(stream: np.ndarray, window: int = 50, z_thresh: float = 3.2) -> int:
    n = len(stream)
    for t in range(2 * window, n):
        ref = stream[t - 2 * window : t - window]
        cur = stream[t - window : t]
        se = math.sqrt((float(np.var(ref, ddof=1)) + float(np.var(cur, ddof=1))) / window)
        if se > 1e-9 and (float(np.mean(cur)) - float(np.mean(ref))) / se > z_thresh:
            return t
    return -1


def detect_cusum(stream: np.ndarray, warmup: int = 60, slack: float = 0.25, thresh: float = 16.5) -> int:
    mu0 = float(np.mean(stream[:warmup]))
    sd0 = max(float(np.std(stream[:warmup], ddof=1)), 0.5)
    g = 0.0
    for t in range(warmup, len(stream)):
        z = (stream[t] - mu0) / sd0
        g = max(0.0, g + z - slack)
        if g > thresh:
            return t
    return -1


def detect_page_hinkley(stream: np.ndarray, warmup: int = 60, delta: float = 0.05, lam: float = 28.0) -> int:
    mean_t = float(np.mean(stream[:warmup]))
    count = warmup
    m_t = 0.0
    M_t = 0.0
    for t in range(warmup, len(stream)):
        count += 1
        x = float(stream[t])
        mean_t += (x - mean_t) / count
        m_t += x - mean_t - delta
        M_t = min(M_t, m_t)
        if m_t - M_t > lam:
            return t
    return -1


def detect_adwin_adaptive(stream: np.ndarray, delta: float = 0.015, min_win: int = 25, max_win: int = 300) -> int:
    """Simplified ADWIN-style adaptive windowing with Bernstein-Hoeffding split bound checked every 5 steps."""
    buf = []
    for t, x in enumerate(stream):
        buf.append(float(x))
        if len(buf) > max_win:
            buf.pop(0)
        n = len(buf)
        if n < 2 * min_win or (t % 5 != 0):
            continue
        arr = np.array(buf)
        var_all = float(np.var(arr, ddof=1))
        csum = np.cumsum(arr)
        total = csum[-1]
        # Check candidate split points (subsampled by 5 for speed)
        for split in range(min_win, n - min_win + 1, 5):
            n0 = split
            n1 = n - split
            mu0 = csum[split - 1] / n0
            mu1 = (total - csum[split - 1]) / n1
            m_harm = 1.0 / (1.0 / n0 + 1.0 / n1)
            delta_p = delta / max(1.0, math.log(n))
            eps_cut = math.sqrt((2.0 / m_harm) * max(var_all, 0.25) * math.log(2.0 / delta_p)) + (2.0 / (3.0 * m_harm)) * math.log(2.0 / delta_p)
            if (mu1 - mu0) > eps_cut:
                return t
    return -1


def generate_stream(rng: np.random.Generator, regime: str):
    T = 1000
    if regime == "abrupt_shift":
        onset = 500
        s = rng.normal(0.0, 1.0, size=T)
        s[onset:] += 1.2
        return s, onset
    elif regime == "gradual_ramp":
        onset = 400
        s = rng.normal(0.0, 1.0, size=T)
        ramp = np.linspace(0.0, 1.5, 300)
        s[onset : onset + 300] += ramp
        s[onset + 300 :] += 1.5
        return s, onset
    raise ValueError(regime)


def paired_t_test(a: list, b: list) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 4),
        "sd_diff": round(sd_d, 4),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(diff < 0.0)),
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["abrupt_shift", "gradual_ramp"]
    detectors = {
        "Fixed-Window-Z": detect_fixed_window_z,
        "CUSUM": detect_cusum,
        "Page-Hinkley": detect_page_hinkley,
        "ADWIN-Adaptive": detect_adwin_adaptive,
    }
    raw = {r: {m: {"delay": [], "cond_delay": [], "far": [], "miss": []} for m in detectors} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            rng = np.random.default_rng(seed * 10 + (1 if regime == "abrupt_shift" else 2))
            streams = [generate_stream(rng, regime) for _ in range(N_STREAMS_PER_SEED)]
            pre_lens = {"Fixed-Window-Z": 100, "CUSUM": 60, "Page-Hinkley": 60, "ADWIN-Adaptive": 60}
            for m, fn in detectors.items():
                delays, cond_delays, false_alarms, misses = [], [], 0, 0
                pre = pre_lens[m]
                for s, onset in streams:
                    idx = fn(s)
                    if idx == -1:
                        misses += 1
                        delays.append(len(s) - onset)
                    elif idx < onset:
                        false_alarms += 1
                        idx2 = fn(s[onset - pre :])
                        if idx2 != -1 and idx2 >= pre:
                            d_val = idx2 - pre
                            delays.append(d_val)
                            cond_delays.append(d_val)
                        else:
                            misses += 1
                            delays.append(len(s) - onset)
                    else:
                        d_val = idx - onset
                        delays.append(d_val)
                        cond_delays.append(d_val)
                raw[regime][m]["delay"].append(float(np.mean(delays)))
                raw[regime][m]["cond_delay"].append(float(np.mean(cond_delays)) if cond_delays else float(len(streams[0][0]) - streams[0][1]))
                raw[regime][m]["far"].append(false_alarms / N_STREAMS_PER_SEED)
                raw[regime][m]["miss"].append(misses / N_STREAMS_PER_SEED)

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in detectors:
            d = raw[r][m]["delay"]
            f = raw[r][m]["far"]
            ms = raw[r][m]["miss"]
            summary[r][m] = {
                "delay_mean": round(float(np.mean(d)), 2),
                "delay_sd": round(float(np.std(d, ddof=1)), 2),
                "cond_delay_mean": round(float(np.mean(raw[r][m]["cond_delay"])), 2),
                "far_mean": round(float(np.mean(f)), 4),
                "far_sd": round(float(np.std(f, ddof=1)), 4),
                "miss_rate": round(float(np.mean(ms)), 4),
            }

    tests = {
        "gradual_ph_vs_fwz_delay": paired_t_test(raw["gradual_ramp"]["Page-Hinkley"]["delay"], raw["gradual_ramp"]["Fixed-Window-Z"]["delay"]),
        "gradual_adwin_vs_fwz_delay": paired_t_test(raw["gradual_ramp"]["ADWIN-Adaptive"]["delay"], raw["gradual_ramp"]["Fixed-Window-Z"]["delay"]),
        "gradual_cusum_vs_fwz_delay": paired_t_test(raw["gradual_ramp"]["CUSUM"]["delay"], raw["gradual_ramp"]["Fixed-Window-Z"]["delay"]),
        "abrupt_ph_vs_fwz_delay": paired_t_test(raw["abrupt_shift"]["Page-Hinkley"]["delay"], raw["abrupt_shift"]["Fixed-Window-Z"]["delay"]),
        "abrupt_adwin_vs_fwz_delay": paired_t_test(raw["abrupt_shift"]["ADWIN-Adaptive"]["delay"], raw["abrupt_shift"]["Fixed-Window-Z"]["delay"]),
    }

    c1_ph = tests["gradual_ph_vs_fwz_delay"]["significant"] and tests["gradual_ph_vs_fwz_delay"]["mean_diff"] < 0
    c2_adwin = tests["gradual_adwin_vs_fwz_delay"]["significant"] and tests["gradual_adwin_vs_fwz_delay"]["mean_diff"] < 0
    c3_far = (
        summary["abrupt_shift"]["Page-Hinkley"]["far_mean"] <= 0.15
        and summary["gradual_ramp"]["Page-Hinkley"]["far_mean"] <= 0.15
        and summary["abrupt_shift"]["ADWIN-Adaptive"]["far_mean"] <= 0.15
        and summary["gradual_ramp"]["ADWIN-Adaptive"]["far_mean"] <= 0.15
    )

    if c1_ph and c2_adwin and c3_far:
        verdict, verdict_en = "成立", "Supported"
    elif (c1_ph or c2_adwin) and c3_far:
        verdict, verdict_en = "部分成立", "Partially Supported"
    elif c1_ph and c2_adwin and not c3_far:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "drift-detect-page-hinkley-adwin-lab--gem32a9--p12",
        "seeds": SEEDS,
        "streams_per_seed": N_STREAMS_PER_SEED,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_gradual_ph_beats_fwz": c1_ph,
            "c2_gradual_adwin_beats_fwz": c2_adwin,
            "c3_far_le_15pct_both_regimes": c3_far,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["Fixed-Window-Z", "CUSUM", "Page-Hinkley", "ADWIN-Adaptive"]
    short_labels = ["Fixed-Z", "CUSUM", "Page-\nHinkley", "ADWIN"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=150)
    panels = [
        ("abrupt_shift", "delay", "Abrupt Shift: Detection Delay (steps)", "Steps after onset (lower=better)"),
        ("gradual_ramp", "delay", "Gradual Ramp: Detection Delay (steps)", "Steps after onset (lower=better)"),
        ("gradual_ramp", "far", "Gradual Ramp: False Alarm Rate", "Pre-drift FAR (lower=better)"),
    ]

    for ax, (regime, metric, title, ylabel) in zip(axes, panels):
        means = np.array([res["summary"][regime][m][f"{metric}_mean"] for m in methods])
        sds = np.array([res["summary"][regime][m][f"{metric}_sd"] for m in methods])
        lower = np.minimum(means, sds)
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        top_y = max(float(np.max(means + sds)), 0.05)
        ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
        ax.set_ylabel(ylabel, fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val = means[idx]
            sd = sds[idx]
            lbl = f"{val:.1f}" if metric == "delay" else f"{val*100:.1f}%"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + sd + top_y * 0.03,
                lbl,
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    fig.suptitle(
        f"P12 Concept Drift Detection (12 Seeds x 25 Streams) | Verdict: {res['verdict_en']}",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    # Step shift of +5 sigma must be detected rapidly by all 4 detectors
    rng = np.random.default_rng(7)
    s = rng.normal(0.0, 0.2, size=600)
    s[300:] += 3.0
    for name, fn in [
        ("Fixed-Window-Z", detect_fixed_window_z),
        ("CUSUM", detect_cusum),
        ("Page-Hinkley", detect_page_hinkley),
        ("ADWIN-Adaptive", detect_adwin_adaptive),
    ]:
        idx = fn(s)
        assert 300 <= idx <= 380, f"{name} failed strong step shift: idx={idx}"
    # Stationary null FAR bound check across 20 independent streams
    null_fa = sum(1 for k in range(20) if detect_page_hinkley(np.random.default_rng(100 + k).normal(0.0, 1.0, size=400)) != -1)
    assert null_fa / 20.0 <= 0.15, f"Page-Hinkley null FAR too high: {null_fa}/20"
    print("P12 self-test: 4/4 detectors PASSED")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res = run_benchmark()
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(out_dir, "benchmark_plot.png"))
    print(json.dumps({"verdict": res["verdict"], "criteria": res["criteria"], "paired_t_tests": res["paired_t_tests"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
