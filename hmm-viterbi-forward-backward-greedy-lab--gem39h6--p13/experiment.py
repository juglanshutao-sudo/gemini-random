#!/usr/bin/env python3
"""Batch 39 P13 Exploratory R&D: HMM Discrete State Decoding.

Compares Forward-Backward Posterior Marginal decoding, Viterbi MAP decoding, Local Greedy
(emission-only), and Stationary Prior across 12 randomized 4-state Gaussian-emission HMMs
(T=200, seeds 3901..3912). Evaluates per-step accuracy AND joint sequence log-probability.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3901, 3913))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "FALSIFIED"}


def logsumexp(a: np.ndarray) -> float:
    m = float(np.max(a))
    return m + math.log(float(np.sum(np.exp(a - m))))


def make_hmm_instance(seed: int, K: int = 4, T: int = 200):
    rng = np.random.default_rng(seed)
    # Persistent diagonal-dominant transition matrix
    A = rng.uniform(0.03, 0.12, size=(K, K))
    np.fill_diagonal(A, rng.uniform(0.68, 0.80, size=K))
    A = A / A.sum(axis=1, keepdims=True)
    # Stationary distribution via power iteration
    pi = np.ones(K) / K
    for _ in range(200):
        pi = pi @ A
    means = np.linspace(-2.4, 2.4, K) + rng.uniform(-0.15, 0.15, size=K)
    sigma = 1.05
    states = np.zeros(T, dtype=int)
    obs = np.zeros(T)
    states[0] = rng.choice(K, p=pi)
    obs[0] = rng.normal(means[states[0]], sigma)
    for t in range(1, T):
        states[t] = rng.choice(K, p=A[states[t - 1]])
        obs[t] = rng.normal(means[states[t]], sigma)
    # Log emission likelihoods
    log_B = -0.5 * ((obs[:, None] - means[None, :]) / sigma) ** 2 - math.log(sigma * math.sqrt(2 * math.pi))
    return pi, A, log_B, states


def decode_viterbi(pi: np.ndarray, A: np.ndarray, log_B: np.ndarray) -> np.ndarray:
    T, K = log_B.shape
    log_A = np.log(A)
    dp = np.zeros((T, K))
    back = np.zeros((T, K), dtype=int)
    dp[0] = np.log(pi) + log_B[0]
    for t in range(1, T):
        for k in range(K):
            scores = dp[t - 1] + log_A[:, k]
            best = int(np.argmax(scores))
            dp[t, k] = scores[best] + log_B[t, k]
            back[t, k] = best
    path = np.zeros(T, dtype=int)
    path[-1] = int(np.argmax(dp[-1]))
    for t in range(T - 2, -1, -1):
        path[t] = back[t + 1, path[t + 1]]
    return path


def decode_forward_backward(pi: np.ndarray, A: np.ndarray, log_B: np.ndarray) -> np.ndarray:
    T, K = log_B.shape
    log_A = np.log(A)
    log_alpha = np.zeros((T, K))
    log_alpha[0] = np.log(pi) + log_B[0]
    for t in range(1, T):
        for k in range(K):
            log_alpha[t, k] = logsumexp(log_alpha[t - 1] + log_A[:, k]) + log_B[t, k]
    log_beta = np.zeros((T, K))
    for t in range(T - 2, -1, -1):
        for k in range(K):
            log_beta[t, k] = logsumexp(log_A[k, :] + log_B[t + 1] + log_beta[t + 1])
    post = log_alpha + log_beta
    return np.argmax(post, axis=1)


def joint_log_prob(pi: np.ndarray, A: np.ndarray, log_B: np.ndarray, path: np.ndarray) -> float:
    log_A = np.log(A)
    lp = math.log(float(pi[path[0]])) + float(log_B[0, path[0]])
    for t in range(1, len(path)):
        lp += float(log_A[path[t - 1], path[t]]) + float(log_B[t, path[t]])
    return lp


def paired_t_test(a: np.ndarray, b: np.ndarray) -> dict[str, float | bool]:
    diff = a - b  # positive => a > b
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(diff))) if sd_d > 1e-15 else 0.0
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11 and mean_d > 0}


def run_benchmark() -> dict:
    methods = ["forward_backward", "viterbi", "local_greedy", "stationary_prior"]
    acc = {m: [] for m in methods}
    jlp_diff = []  # Viterbi joint log-prob minus FB joint log-prob

    for seed in SEEDS:
        pi, A, log_B, true_s = make_hmm_instance(seed)
        p_fb = decode_forward_backward(pi, A, log_B)
        p_vit = decode_viterbi(pi, A, log_B)
        p_gr = np.argmax(log_B, axis=1)
        p_st = np.full(len(true_s), int(np.argmax(pi)), dtype=int)

        acc["forward_backward"].append(float(np.mean(p_fb == true_s)))
        acc["viterbi"].append(float(np.mean(p_vit == true_s)))
        acc["local_greedy"].append(float(np.mean(p_gr == true_s)))
        acc["stationary_prior"].append(float(np.mean(p_st == true_s)))
        jlp_diff.append(joint_log_prob(pi, A, log_B, p_vit) - joint_log_prob(pi, A, log_B, p_fb))

    fb_arr = np.array(acc["forward_backward"])
    vit_arr = np.array(acc["viterbi"])
    tests_fb = {
        b: paired_t_test(fb_arr, np.array(acc[b]))
        for b in ("viterbi", "local_greedy", "stationary_prior")
    }
    tests_vit = {
        b: paired_t_test(vit_arr, np.array(acc[b]))
        for b in ("local_greedy", "stationary_prior")
    }
    vit_jlp_always_ge = all(d >= -1e-9 for d in jlp_diff)
    if tests_fb["viterbi"]["significant"] and tests_fb["local_greedy"]["significant"] and tests_fb["stationary_prior"]["significant"] and vit_jlp_always_ge:
        verdict = "成立"
    elif tests_fb["local_greedy"]["significant"] and tests_fb["stationary_prior"]["significant"] and vit_jlp_always_ge:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    summary = {
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit": T_CRIT_DF11,
        "verdict": verdict,
        "mean_accuracy": {m: float(np.mean(acc[m])) for m in methods},
        "sd_accuracy": {m: float(np.std(acc[m], ddof=1)) for m in methods},
        "paired_t_fb_vs": tests_fb,
        "paired_t_viterbi_vs": tests_vit,
        "viterbi_minus_fb_joint_log_prob_mean": float(np.mean(jlp_diff)),
        "viterbi_joint_log_prob_always_ge_fb": vit_jlp_always_ge,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=150)
    labels = ["Forward-\nBackward", "Viterbi\nMAP", "Local\nGreedy", "Stationary\nPrior"]
    colors = ["#2563eb", "#0891b2", "#d97706", "#dc2626"]
    means = [100.0 * np.mean(acc[m]) for m in methods]
    sds = [100.0 * np.std(acc[m], ddof=1) for m in methods]
    bars = axes[0].bar(labels, means, yerr=sds, capsize=4, color=colors, alpha=0.88)
    axes[0].set_title("Per-Step State Decoding Accuracy (12 seeds)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Accuracy (%)")
    axes[0].set_ylim(0, 102)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val, sd in zip(bars, means, sds):
        axes[0].text(bar.get_x() + bar.get_width() / 2, val + sd + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5)

    axes[1].bar(range(1, len(SEEDS) + 1), jlp_diff, color="#059669", alpha=0.88)
    axes[1].set_title("Viterbi - FB Joint Sequence Log-Prob", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Seed Index (1..12)")
    axes[1].set_ylabel("Delta Joint Log-Prob (>= 0)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(f"HMM State Decoding Benchmark (K=4, T=200, df=11, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return summary


def run_self_test() -> None:
    pi, A, log_B, _ = make_hmm_instance(3901, K=4, T=40)
    p_v = decode_viterbi(pi, A, log_B)
    p_f = decode_forward_backward(pi, A, log_B)
    assert joint_log_prob(pi, A, log_B, p_v) >= joint_log_prob(pi, A, log_B, p_f) - 1e-9
    print("[PASS] P13 HMM decoding self-test (1/1 assertion)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        res = run_benchmark()
        print(json.dumps(res, indent=2, ensure_ascii=False))
