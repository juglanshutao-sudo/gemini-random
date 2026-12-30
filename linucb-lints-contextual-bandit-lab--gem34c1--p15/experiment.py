#!/usr/bin/env python3
"""
P15 Exploratory R&D Lab: Contextual Bandits — LinUCB & Linear-TS vs Context-Free UCB1 & Epsilon-Greedy
across Linear-Contextual and Nonlinear-Misspecified reward environments (12 seeds: 3401..3412).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3401, 3413))
T_CRIT_11 = 2.201

def run_env(regime: str, policy: str, rng: np.random.Generator, T=600, K=5, d=6):
    # Arm parameters
    thetas = rng.normal(0.0, 1.0, size=(K, d))
    thetas /= np.linalg.norm(thetas, axis=1, keepdims=True)
    # Fixed contextual biases for nonlinear misspecification
    quad_w = rng.normal(0.0, 1.0, size=(K, d))
    quad_w /= np.linalg.norm(quad_w, axis=1, keepdims=True)

    counts = np.zeros(K)
    sums = np.zeros(K)
    A_inv = [np.eye(d) for _ in range(K)]
    b = [np.zeros(d) for _ in range(K)]
    alpha_ucb = 1.0
    v_ts = 0.25

    regret = 0.0
    for t in range(1, T + 1):
        x = rng.normal(0.0, 1.0, size=d)
        x /= np.linalg.norm(x)
        if regime == "linear_contextual":
            means = thetas @ x
        else:
            # Purely symmetric quadratic interaction: E[r|x] has zero linear correlation with x!
            means = (quad_w @ (x * x)) + 0.15 * np.arange(K) / K
        opt = float(np.max(means))

        if policy == "Epsilon-Greedy":
            if rng.random() < 0.10 or t <= K:
                a = (t - 1) if t <= K else int(rng.integers(0, K))
            else:
                a = int(np.argmax(sums / np.maximum(1.0, counts)))
        elif policy == "UCB1":
            if t <= K:
                a = t - 1
            else:
                a = int(np.argmax(sums / counts + np.sqrt(2.0 * math.log(t) / counts)))
        elif policy == "LinUCB":
            scores = []
            for k in range(K):
                th_hat = A_inv[k] @ b[k]
                conf = alpha_ucb * math.sqrt(max(0.0, float(x @ A_inv[k] @ x)))
                scores.append(float(th_hat @ x) + conf)
            a = int(np.argmax(scores))
        else:  # Linear-TS
            scores = []
            for k in range(K):
                th_hat = A_inv[k] @ b[k]
                cov = (v_ts ** 2) * 0.5 * (A_inv[k] + A_inv[k].T)
                th_s = rng.multivariate_normal(th_hat, cov)
                scores.append(float(th_s @ x))
            a = int(np.argmax(scores))

        r = float(means[a] + rng.normal(0.0, 0.25))
        regret += opt - float(means[a])
        counts[a] += 1.0
        sums[a] += r
        if policy in ("LinUCB", "Linear-TS"):
            # Sherman-Morrison rank-1 inverse update
            Ax = A_inv[a] @ x
            denom = 1.0 + float(x @ Ax)
            A_inv[a] = A_inv[a] - np.outer(Ax, Ax) / denom
            b[a] = b[a] + r * x
    return regret

def paired_t(a, b):
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(d))) if sd_d > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 4),
        "sd_diff": round(sd_d, 4),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(d < 0)),
        "total_seeds": len(d),
    }

def run_self_test() -> int:
    rng = np.random.default_rng(15)
    d = 6
    A = np.eye(d)
    A_inv = np.eye(d)
    for _ in range(30):
        x = rng.normal(0, 1, size=d)
        Ax = A_inv @ x
        A_inv = A_inv - np.outer(Ax, Ax) / (1.0 + float(x @ Ax))
        A = A + np.outer(x, x)
    assert np.allclose(A_inv, np.linalg.inv(A), atol=1e-10), "Sherman-Morrison drift"
    r_lin = run_env("linear_contextual", "LinUCB", np.random.default_rng(1), T=100)
    assert r_lin >= 0.0 and math.isfinite(r_lin)
    print("P15 self-test: 2/2 Sherman-Morrison & bandit sanity checks PASSED")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(run_self_test())

    policies = ["Epsilon-Greedy", "UCB1", "LinUCB", "Linear-TS"]
    regimes = ["linear_contextual", "nonlinear_misspecified"]
    per_seed = {r: {p: [] for p in policies} for r in regimes}

    for seed in SEEDS:
        for reg in regimes:
            for pol in policies:
                # Independent paired streams per seed & regime
                vals = [run_env(reg, pol, np.random.default_rng(seed * 1000 + tr * 10 + (1 if reg == "linear_contextual" else 2))) for tr in range(4)]
                per_seed[reg][pol].append(round(float(np.mean(vals)), 3))

    summary = {
        r: {
            p: {"regret_mean": round(float(np.mean(per_seed[r][p])), 2), "regret_sd": round(float(np.std(per_seed[r][p], ddof=1)), 2)}
            for p in policies
        }
        for r in regimes
    }
    tests = {
        "lin_linucb_vs_ucb1": paired_t(per_seed["linear_contextual"]["LinUCB"], per_seed["linear_contextual"]["UCB1"]),
        "lin_lints_vs_ucb1": paired_t(per_seed["linear_contextual"]["Linear-TS"], per_seed["linear_contextual"]["UCB1"]),
        "lin_lints_vs_linucb": paired_t(per_seed["linear_contextual"]["Linear-TS"], per_seed["linear_contextual"]["LinUCB"]),
        "nonlin_linucb_vs_ucb1": paired_t(per_seed["nonlinear_misspecified"]["LinUCB"], per_seed["nonlinear_misspecified"]["UCB1"]),
    }
    c1 = tests["lin_linucb_vs_ucb1"]["significant"] and tests["lin_linucb_vs_ucb1"]["mean_diff"] < 0
    c2 = tests["lin_lints_vs_ucb1"]["significant"] and tests["lin_lints_vs_ucb1"]["mean_diff"] < 0
    # c3 tests whether LinUCB retains advantage under pure quadratic misspecification (expected to fail -> conditional/partial!)
    c3 = tests["nonlin_linucb_vs_ucb1"]["significant"] and tests["nonlin_linucb_vs_ucb1"]["mean_diff"] < 0
    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif c1 and c2 and not c3:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    out = {
        "project_id": "linucb-lints-contextual-bandit-lab--gem34c1--p15",
        "seeds": SEEDS,
        "horizon": 600,
        "arms": 5,
        "dim": 6,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_linear_linucb_beats_ucb1": c1,
            "c2_linear_lints_beats_ucb1": c2,
            "c3_nonlinear_linucb_beats_ucb1": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
        "per_seed": per_seed,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=130)
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    titles = [("linear_contextual", "Linear-Contextual (T=600, K=5, d=6)"), ("nonlinear_misspecified", "Quadratic-Misspecified (T=600, K=5, d=6)")]
    for ax, (reg, title) in zip(axes, titles):
        means = [summary[reg][p]["regret_mean"] for p in policies]
        sds = [summary[reg][p]["regret_sd"] for p in policies]
        bars = ax.bar(policies, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", alpha=0.9)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Cumulative Regret (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=15)
        ymax = max(m + s for m, s in zip(means, sds))
        ax.set_ylim(0, ymax * 1.16)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val + sd + ymax * 0.025, f"{val:.1f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle(f"P15: Contextual vs Context-Free Bandits (12 seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)
    print(f"P15 done: verdict={verdict} ({verdict_en}) | c1={c1} c2={c2} c3={c3}")

if __name__ == "__main__":
    main()
