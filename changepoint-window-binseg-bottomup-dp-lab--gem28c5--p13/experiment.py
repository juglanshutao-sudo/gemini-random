#!/usr/bin/env python3
"""Exploratory R&D Lab P13 (Batch 28): Offline Changepoint Segmentation Benchmark (12 Seeds).

Compares 4 offline changepoint algorithms for K=3 changepoints on N=160 series across 12 seeds:
  - SlidingWindow (local window mean-contrast peak picker)
  - BinarySeg (greedy recursive single-split)
  - BottomUp (agglomerative merging from width-8 atoms)
  - ExactDP (exact dynamic programming minimizing sum of squared residuals)

Regimes:
  - step_changes: 3 well-spaced step jumps (at t=40, 85, 125).
  - short_pulse: Short narrow pulse of width 14 hidden in the middle (at t=72, 86, 125) — classic BinSeg masking regime.

Preregistered Hypotheses:
  H1 (Step Changes): ExactDP achieves F1 >= 0.85 (tolerance +-4) and beats SlidingWindow.
  H2 (Short Pulse Masking): ExactDP beats greedy BinarySeg by >= 0.15 F1 on short_pulse.
  H3 (Runtime): ExactDP is faster than BinarySeg on N=160 series.
"""
import argparse, json, math, statistics, sys, time
from pathlib import Path
import numpy as np

SEEDS = list(range(2801, 2813))
N_LEN = 160
K_CPS = 3


def gen_series(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 0.55, size=N_LEN)
    if regime == "step_changes":
        cps = [40, 85, 125]
        x[40:85] += 2.0
        x[85:125] -= 1.5
        x[125:] += 2.5
    else:
        # Short narrow pulse [72, 86) + outer step at 125: symmetric pulse cancels in global 1-split BinSeg
        cps = [72, 86, 125]
        x[72:86] += 2.6
        x[125:] += 1.6
    return x, cps


def seg_cost_prefix(x: np.ndarray):
    cs1 = np.concatenate([[0.0], np.cumsum(x)])
    cs2 = np.concatenate([[0.0], np.cumsum(x * x)])
    return cs1, cs2


def cost(cs1, cs2, l: int, r: int) -> float:
    n = r - l
    if n <= 0:
        return 0.0
    s1 = cs1[r] - cs1[l]
    s2 = cs2[r] - cs2[l]
    return max(0.0, float(s2 - (s1 * s1) / n))


def detect_window(x: np.ndarray, k: int = 3, w: int = 12):
    scores = []
    for t in range(w, len(x) - w):
        scores.append((abs(float(np.mean(x[t:t + w]) - np.mean(x[t - w:t]))), t))
    scores.sort(reverse=True)
    chosen = []
    for _, t in scores:
        if all(abs(t - c) >= 8 for c in chosen):
            chosen.append(t)
            if len(chosen) == k:
                break
    return sorted(chosen)


def detect_binseg(x: np.ndarray, k: int = 3, min_sz: int = 6):
    cs1, cs2 = seg_cost_prefix(x)
    segs = [(0, len(x))]
    cps = []
    for _ in range(k):
        best_gain, best_idx, best_t = -1.0, -1, -1
        for idx, (l, r) in enumerate(segs):
            if r - l < 2 * min_sz:
                continue
            base = cost(cs1, cs2, l, r)
            for t in range(l + min_sz, r - min_sz + 1):
                gain = base - (cost(cs1, cs2, l, t) + cost(cs1, cs2, t, r))
                if gain > best_gain:
                    best_gain, best_idx, best_t = gain, idx, t
        if best_idx == -1:
            break
        l, r = segs.pop(best_idx)
        segs.extend([(l, best_t), (best_t, r)])
        cps.append(best_t)
    return sorted(cps)


def detect_bottomup(x: np.ndarray, k: int = 3, atom: int = 8):
    cs1, cs2 = seg_cost_prefix(x)
    bounds = list(range(0, len(x), atom))
    if bounds[-1] != len(x):
        bounds.append(len(x))
    while len(bounds) - 1 > k + 1:
        best_pen, best_i = float("inf"), -1
        for i in range(1, len(bounds) - 1):
            l, m, r = bounds[i - 1], bounds[i], bounds[i + 1]
            pen = cost(cs1, cs2, l, r) - (cost(cs1, cs2, l, m) + cost(cs1, cs2, m, r))
            if pen < best_pen:
                best_pen, best_i = pen, i
        bounds.pop(best_i)
    return bounds[1:-1]


def detect_exact_dp(x: np.ndarray, k: int = 3, min_sz: int = 6):
    n = len(x)
    cs1, cs2 = seg_cost_prefix(x)
    # dp[m][j] = min cost to partition x[0:j] into m segments (m = 1..k+1)
    M = k + 1
    dp = [[float("inf")] * (n + 1) for _ in range(M + 1)]
    prev = [[-1] * (n + 1) for _ in range(M + 1)]
    for j in range(min_sz, n + 1):
        dp[1][j] = cost(cs1, cs2, 0, j)
    for m in range(2, M + 1):
        for j in range(m * min_sz, n + 1):
            best_c, best_i = float("inf"), -1
            for i in range((m - 1) * min_sz, j - min_sz + 1):
                c = dp[m - 1][i] + cost(cs1, cs2, i, j)
                if c < best_c:
                    best_c, best_i = c, i
            dp[m][j] = best_c
            prev[m][j] = best_i
    cps = []
    cur = n
    for m in range(M, 1, -1):
        cur = prev[m][cur]
        cps.append(cur)
    return sorted(cps)


def f1_score(true_cps, pred_cps, tol: int = 4) -> float:
    used = set()
    tp = 0
    for tc in true_cps:
        best_j, best_d = -1, tol + 1
        for j, pc in enumerate(pred_cps):
            if j not in used and abs(pc - tc) <= tol and abs(pc - tc) < best_d:
                best_d, best_j = abs(pc - tc), j
        if best_j != -1:
            used.add(best_j)
            tp += 1
    if tp == 0:
        return 0.0
    p = tp / max(len(pred_cps), 1)
    r = tp / max(len(true_cps), 1)
    return 2 * p * r / (p + r)


def run_self_test() -> int:
    x = np.concatenate([np.zeros(40), np.full(45, 3.0), np.full(40, -2.0), np.full(35, 2.0)])
    assert detect_exact_dp(x, 3) == [40, 85, 125]
    assert detect_binseg(x, 3) == [40, 85, 125]
    print("[PASS] P13 changepoint self-test passed (noiseless exact recovery [40, 85, 125]).")
    return 0


def run_benchmark():
    algos = [
        ("SlidingWindow", detect_window),
        ("BinarySeg", detect_binseg),
        ("BottomUp", detect_bottomup),
        ("ExactDP", detect_exact_dp),
    ]
    regimes = ["step_changes", "short_pulse"]
    summary = {r: {} for r in regimes}
    for r in regimes:
        for name, fn in algos:
            f1s, ms = [], []
            for sd in SEEDS:
                x, truth = gen_series(r, sd)
                t0 = time.perf_counter()
                pred = fn(x, K_CPS)
                ms.append((time.perf_counter() - t0) * 1000.0)
                f1s.append(f1_score(truth, pred, tol=4))
            summary[r][name] = {
                "f1_mean": round(statistics.mean(f1s), 4),
                "f1_std": round(statistics.stdev(f1s), 4),
                "time_ms_mean": round(statistics.mean(ms), 3),
            }

    dp_step = summary["step_changes"]["ExactDP"]["f1_mean"]
    win_step = summary["step_changes"]["SlidingWindow"]["f1_mean"]
    dp_pulse = summary["short_pulse"]["ExactDP"]["f1_mean"]
    bs_pulse = summary["short_pulse"]["BinarySeg"]["f1_mean"]

    h1 = (dp_step >= 0.85) and (dp_step > win_step)
    h2 = (dp_pulse - bs_pulse) >= 0.15
    h3 = summary["step_changes"]["ExactDP"]["time_ms_mean"] < summary["step_changes"]["BinarySeg"]["time_ms_mean"]

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-28c5",
        "project_id": "changepoint-window-binseg-bottomup-dp-lab--gem28c5--p13",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_dp_vs_window_step": [dp_step, win_step],
            "H1_pass": h1,
            "H2_dp_minus_binseg_pulse": round(dp_pulse - bs_pulse, 4),
            "H2_pass": h2,
            "H3_dp_vs_binseg_ms": [
                summary["step_changes"]["ExactDP"]["time_ms_mean"],
                summary["step_changes"]["BinarySeg"]["time_ms_mean"],
            ],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [a[0] for a in algos]
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, r, title in zip(axes, regimes, ["Step Changes (Well-Spaced)", "Short Narrow Pulse (Masking Regime)"]):
        vals = [summary[r][n]["f1_mean"] for n in names]
        stds = [summary[r][n]["f1_std"] for n in names]
        bars = ax.bar(names, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Changepoint F1 Score (tol = ±4)")
        ax.set_ylim(0, 1.15)
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=12)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Offline Changepoint Segmentation Benchmark (12 Seeds, N=160, K=3)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P13] Verdict={verdict} | H1={h1} (DP={dp_step:.3f} vs Win={win_step:.3f}) H2={h2} (pulse DP={dp_pulse:.3f} vs BS={bs_pulse:.3f}) H3={h3}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
