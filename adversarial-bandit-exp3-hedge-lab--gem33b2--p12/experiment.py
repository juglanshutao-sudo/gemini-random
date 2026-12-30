#!/usr/bin/env python3
"""
P12 Exploratory R&D Lab: Adversarial vs Stochastic Bandits (T=2000, K=6)
Compares UCB1, Thompson-Sampling, EXP3, and EXP3-IX across Stationary Stochastic vs Periodic-Adversarial Flipping regimes
using Common Random Numbers (CRN) across 12 seeds (3301..3312).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3301, 3313))
T_CRIT_11 = 2.201
T = 2000
K = 6
TRIALS_PER_SEED = 8


def generate_reward_matrix(rng: np.random.Generator, regime: str) -> np.ndarray:
    if regime == "stationary_stochastic":
        probs = np.array([0.75, 0.58, 0.48, 0.40, 0.32, 0.25])
        return (rng.random((T, K)) < probs[None, :]).astype(float)
    elif regime == "adversarial_flipping":
        # Non-stationary adversarial schedule: arms 0 and 1 alternate dominance in 250-step epochs,
        # while arm 2 stays steady at 0.56 (making arm 2 competitive in hindsight while deceiving greedy/UCB)
        R = np.zeros((T, K), dtype=float)
        for t in range(T):
            epoch = (t // 250) % 2
            if epoch == 0:
                p = np.array([0.88, 0.12, 0.56, 0.35, 0.30, 0.25])
            else:
                p = np.array([0.12, 0.88, 0.56, 0.35, 0.30, 0.25])
            R[t] = (rng.random(K) < p).astype(float)
        return R
    raise ValueError(regime)


def run_policy(policy: str, R: np.ndarray, rng: np.random.Generator) -> float:
    best_fixed_total = float(np.max(np.sum(R, axis=0)))
    total_reward = 0.0
    if policy == "UCB1":
        counts = np.zeros(K, dtype=int)
        sums = np.zeros(K, dtype=float)
        for t in range(T):
            if t < K:
                arm = t
            else:
                arm = int(np.argmax(sums / counts + np.sqrt(2.0 * math.log(t + 1) / counts)))
            r = R[t, arm]
            counts[arm] += 1
            sums[arm] += r
            total_reward += r
    elif policy == "Thompson-Sampling":
        s = np.ones(K, dtype=float)
        f = np.ones(K, dtype=float)
        for t in range(T):
            arm = int(np.argmax(rng.beta(s, f)))
            r = R[t, arm]
            if r > 0.5:
                s[arm] += 1.0
            else:
                f[arm] += 1.0
            total_reward += r
    elif policy == "EXP3":
        eta = math.sqrt(2.0 * math.log(K) / (T * K))
        log_w = np.zeros(K, dtype=float)
        for t in range(T):
            lw = log_w - np.max(log_w)
            w = np.exp(lw)
            probs = (1.0 - eta) * (w / np.sum(w)) + eta / K
            arm = int(rng.choice(K, p=probs))
            r = R[t, arm]
            loss_hat = (1.0 - r) / probs[arm]
            log_w[arm] -= eta * loss_hat
            total_reward += r
    elif policy == "EXP3-IX":
        # Neu (2015) Implicit Exploration EXP3-IX: gamma = eta / 2
        eta = math.sqrt(2.0 * math.log(K) / (T * K))
        gamma = 0.5 * eta
        log_w = np.zeros(K, dtype=float)
        for t in range(T):
            lw = log_w - np.max(log_w)
            w = np.exp(lw)
            probs = w / np.sum(w)
            arm = int(rng.choice(K, p=probs))
            r = R[t, arm]
            loss_hat = (1.0 - r) / (probs[arm] + gamma)
            log_w[arm] -= eta * loss_hat
            total_reward += r
    else:
        raise ValueError(policy)
    return best_fixed_total - total_reward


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
    regimes = ["stationary_stochastic", "adversarial_flipping"]
    policies = ["UCB1", "Thompson-Sampling", "EXP3", "EXP3-IX"]
    raw = {r: {p: [] for p in policies} for r in regimes}

    for r_idx, regime in enumerate(regimes):
        for seed in SEEDS:
            tape_rng = np.random.default_rng(seed * 1000 + r_idx)
            tapes = [generate_reward_matrix(tape_rng, regime) for _ in range(TRIALS_PER_SEED)]
            for p_idx, pol in enumerate(policies):
                pol_rng = np.random.default_rng(seed * 100 + p_idx * 10 + r_idx)
                regs = [run_policy(pol, tapes[k], pol_rng) for k in range(TRIALS_PER_SEED)]
                raw[regime][pol].append(float(np.mean(regs)))

    summary = {}
    for regime in regimes:
        summary[regime] = {}
        for pol in policies:
            vals = raw[regime][pol]
            summary[regime][pol] = {
                "regret_mean": round(float(np.mean(vals)), 2),
                "regret_sd": round(float(np.std(vals, ddof=1)), 2),
            }

    tests = {
        "adv_exp3ix_vs_ucb1": paired_t_test(raw["adversarial_flipping"]["EXP3-IX"], raw["adversarial_flipping"]["UCB1"]),
        "adv_exp3ix_vs_ts": paired_t_test(raw["adversarial_flipping"]["EXP3-IX"], raw["adversarial_flipping"]["Thompson-Sampling"]),
        "adv_exp3ix_vs_exp3": paired_t_test(raw["adversarial_flipping"]["EXP3-IX"], raw["adversarial_flipping"]["EXP3"]),
        "stat_ts_vs_exp3ix": paired_t_test(raw["stationary_stochastic"]["Thompson-Sampling"], raw["stationary_stochastic"]["EXP3-IX"]),
        "stat_exp3ix_vs_exp3": paired_t_test(raw["stationary_stochastic"]["EXP3-IX"], raw["stationary_stochastic"]["EXP3"]),
    }

    # Falsifiable Hypothesis H1:
    # (c1) Under adversarial flipping, EXP3-IX significantly beats Thompson-Sampling & UCB1 on external regret;
    # (c2) EXP3-IX significantly reduces variance/regret vs vanilla EXP3 in at least one regime;
    # (c3) Under stationary stochastic rewards, Thompson-Sampling significantly beats EXP3-IX (price of adversarial robustness).
    c1 = (tests["adv_exp3ix_vs_ts"]["significant"] and tests["adv_exp3ix_vs_ts"]["mean_diff"] < 0) and (
        tests["adv_exp3ix_vs_ucb1"]["significant"] and tests["adv_exp3ix_vs_ucb1"]["mean_diff"] < 0
    )
    c2 = (tests["adv_exp3ix_vs_exp3"]["significant"] and tests["adv_exp3ix_vs_exp3"]["mean_diff"] < 0) or (
        tests["stat_exp3ix_vs_exp3"]["significant"] and tests["stat_exp3ix_vs_exp3"]["mean_diff"] < 0
    )
    c3 = tests["stat_ts_vs_exp3ix"]["significant"] and tests["stat_ts_vs_exp3ix"]["mean_diff"] < 0

    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif (c1 and c3) or (c2 and c3):
        verdict, verdict_en = "部分成立", "Partially Supported"
    elif c1 or c2:
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "adversarial-bandit-exp3-hedge-lab--gem33b2--p12",
        "seeds": SEEDS,
        "horizon": T,
        "arms": K,
        "trials_per_seed": TRIALS_PER_SEED,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_adv_exp3ix_beats_ts_and_ucb1": c1,
            "c2_exp3ix_beats_vanilla_exp3": c2,
            "c3_stat_ts_beats_exp3ix_robustness_cost": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    policies = ["UCB1", "Thompson-Sampling", "EXP3", "EXP3-IX"]
    short = ["UCB1", "Thompson", "EXP3", "EXP3-IX"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    panels = [
        ("stationary_stochastic", "Stationary Stochastic Regime (T=2000, K=6)"),
        ("adversarial_flipping", "Adversarial Flipping Regime (250-Step Epochs)"),
    ]
    for ax, (reg, title) in zip(axes, panels):
        means = np.array([res["summary"][reg][p]["regret_mean"] for p in policies])
        sds = np.array([res["summary"][reg][p]["regret_sd"] for p in policies])
        x = np.arange(len(policies))
        min_val = float(np.min(means - sds))
        top_y = float(np.max(means + sds))
        if min_val < 0:
            bars = ax.bar(x, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
            ax.axhline(0.0, color="#0f172a", linewidth=0.9)
            span = max(top_y - min_val, 10.0)
            ax.set_ylim(min_val - 0.18 * span, top_y + 0.22 * span)
        else:
            lower = np.minimum(means, sds)
            bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
            ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short, fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        ax.set_ylabel("External Regret vs Best Fixed Arm (lower=better)", fontsize=8.8)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val, sd = means[idx], sds[idx]
            offset = (top_y - min(0.0, min_val)) * 0.03
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + offset if val >= 0 else val - sd - offset, f"{val:.1f}", ha="center", va="bottom" if val >= 0 else "top", fontsize=9, fontweight="bold")

    fig.suptitle(f"P12 Adversarial vs Stochastic Bandits (CRN, 12 Seeds x 8 Trials) | Verdict: {res['verdict_en']}", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    rng = np.random.default_rng(7)
    R = np.zeros((T, K))
    R[:, 0] = 1.0  # Arm 0 always wins
    for pol in ["UCB1", "Thompson-Sampling", "EXP3", "EXP3-IX"]:
        reg = run_policy(pol, R, rng)
        assert reg < 250.0, f"{pol} failed deterministic best-arm test: reg={reg}"
    print("P12 self-test: 4/4 policies PASSED")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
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
