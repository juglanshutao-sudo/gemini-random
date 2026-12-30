#!/usr/bin/env python3
"""P15 Exploratory R&D: EpsGreedy, UCB1, Discounted-UCB, and SlidingWindow-TS on abrupt non-stationary bandits (12 seeds)."""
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

def make_env(T=1200, K=8):
    # 3 regimes of length 400 with abrupt optimal-arm shifts
    p1 = np.array([0.75, 0.45, 0.35, 0.30, 0.25, 0.20, 0.15, 0.10])
    p2 = np.array([0.20, 0.30, 0.35, 0.78, 0.25, 0.40, 0.15, 0.10])
    p3 = np.array([0.15, 0.25, 0.30, 0.20, 0.35, 0.40, 0.80, 0.22])
    probs = np.zeros((T, K))
    probs[:400] = p1; probs[400:800] = p2; probs[800:] = p3
    return probs

def run_algo(name, probs, rng):
    T, K = probs.shape
    regret = 0.0
    if name == "EpsGreedy":
        n = np.zeros(K); s = np.zeros(K)
        for t in range(T):
            a = int(rng.integers(0, K)) if (t < K or rng.random() < 0.1) else int(np.argmax(s / np.maximum(n, 1)))
            r = float(rng.random() < probs[t, a])
            n[a] += 1; s[a] += r
            regret += float(np.max(probs[t]) - probs[t, a])
    elif name == "UCB1":
        n = np.zeros(K); s = np.zeros(K)
        for t in range(T):
            if t < K: a = t
            else:
                ucb = s / n + np.sqrt(1.5 * math.log(t + 1) / n)
                a = int(np.argmax(ucb))
            r = float(rng.random() < probs[t, a])
            n[a] += 1; s[a] += r
            regret += float(np.max(probs[t]) - probs[t, a])
    elif name == "Discounted-UCB":
        gamma = 0.992
        n = np.zeros(K); s = np.zeros(K)
        for t in range(T):
            n *= gamma; s *= gamma
            if t < K: a = t
            else:
                nt = float(np.sum(n)) + 1e-9
                ucb = s / np.maximum(n, 1e-6) + np.sqrt(0.8 * math.log(max(nt, 2.0)) / np.maximum(n, 1e-6))
                a = int(np.argmax(ucb))
            r = float(rng.random() < probs[t, a])
            n[a] += 1; s[a] += r
            regret += float(np.max(probs[t]) - probs[t, a])
    elif name == "SW-TS":
        W = 120
        hist_a = []; hist_r = []
        for t in range(T):
            lo = max(0, t - W)
            # Sliding window Beta posterior
            wa = np.array(hist_a[lo:t], dtype=int)
            wr = np.array(hist_r[lo:t], dtype=float)
            samples = np.empty(K)
            for k in range(K):
                m = (wa == k)
                succ = float(np.sum(wr[m])) if len(wa) else 0.0
                cnt = float(np.sum(m)) if len(wa) else 0.0
                samples[k] = rng.beta(1.0 + succ, 1.0 + (cnt - succ))
            a = int(np.argmax(samples))
            r = float(rng.random() < probs[t, a])
            hist_a.append(a); hist_r.append(r)
            regret += float(np.max(probs[t]) - probs[t, a])
    return regret

def run_benchmark():
    out_dir = Path(__file__).parent
    probs = make_env(1200, 8)
    methods = ["EpsGreedy", "UCB1", "Discounted-UCB", "SW-TS"]
    reg = {m: [] for m in methods}
    for seed in SEEDS:
        for m in methods:
            reg[m].append(run_algo(m, probs, np.random.default_rng(seed)))

    t_sw_ucb, d_sw_ucb = paired_t(reg["SW-TS"], reg["UCB1"])
    t_du_ucb, d_du_ucb = paired_t(reg["Discounted-UCB"], reg["UCB1"])
    t_sw_du, d_sw_du = paired_t(reg["SW-TS"], reg["Discounted-UCB"])

    # H1: Both forgetting methods beat stationary UCB1, AND SW-TS beats Discounted-UCB
    if t_sw_ucb < -T_CRIT and t_du_ucb < -T_CRIT and t_sw_du < -T_CRIT:
        verdict = "成立"
    elif t_sw_ucb < -T_CRIT and t_du_ucb < -T_CRIT:
        verdict = "有条件成立"
    elif t_sw_ucb < -T_CRIT or t_du_ucb < -T_CRIT:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-37f4",
        "slot": "P15",
        "seeds": SEEDS,
        "mean_regret": {m: round(float(np.mean(reg[m])), 2) for m in methods},
        "std_regret": {m: round(float(np.std(reg[m], ddof=1)), 2) for m in methods},
        "paired_t": {
            "SWTS_vs_UCB1": {"t": round(t_sw_ucb, 3), "mean_diff": round(d_sw_ucb, 2)},
            "DiscUCB_vs_UCB1": {"t": round(t_du_ucb, 3), "mean_diff": round(d_du_ucb, 2)},
            "SWTS_vs_DiscUCB": {"t": round(t_sw_du, 3), "mean_diff": round(d_sw_du, 2)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("CONDITIONAL" if verdict == "有条件成立" else ("PARTIAL" if verdict == "部分成立" else "FALSIFIED")),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7.8, 4.4), dpi=130)
    ms = [np.mean(reg[m]) for m in methods]
    ss = [np.std(reg[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#ffa657", "#58a6ff", "#3fb950"]
    bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
    top = max(m + s for m, s in zip(ms, ss))
    ax.set_ylim(0, top * 1.26)
    for b_bar, val, err in zip(bars, ms, ss):
        ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.035, f"{val:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Cumulative Regret (T=1200, lower=better)")
    ax.set_title(f"P15 Abrupt Non-Stationary Bandit (Verdict: {summary['verdict_en']})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        p = make_env(120, 8)
        for m in ("EpsGreedy", "UCB1", "Discounted-UCB", "SW-TS"):
            r = run_algo(m, p, np.random.default_rng(1))
            assert r >= 0.0 and math.isfinite(r)
        print("[PASS] P15 non-stationary bandit self-test")
        sys.exit(0)
    run_benchmark()
