#!/usr/bin/env python3
"""Exploratory R&D (P13): Shannon-Fano vs Huffman vs Fixed-Length vs Shannon Entropy."""
import heapq
import json
import math
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(6101, 6113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def huffman_lengths(probs: list[float]) -> dict[int, int]:
    if len(probs) == 1:
        return {0: 1}
    heap = [(p, i, [i]) for i, p in enumerate(probs)]
    heapq.heapify(heap)
    lengths = {i: 0 for i in range(len(probs))}
    uid = len(probs)
    while len(heap) > 1:
        p1, _, syms1 = heapq.heappop(heap)
        p2, _, syms2 = heapq.heappop(heap)
        for s in syms1:
            lengths[s] += 1
        for s in syms2:
            lengths[s] += 1
        heapq.heappush(heap, (p1 + p2, uid, syms1 + syms2))
        uid += 1
    return lengths


def shannon_fano_lengths(probs: list[float]) -> dict[int, int]:
    if len(probs) == 1:
        return {0: 1}
    items = sorted([(p, i) for i, p in enumerate(probs)], key=lambda x: (-x[0], x[1]))
    lengths = {i: 0 for i in range(len(probs))}

    def split(sub: list[tuple[float, int]]) -> None:
        if len(sub) <= 1:
            return
        total = sum(p for p, _ in sub)
        best_idx = 1
        best_diff = float("inf")
        acc = 0.0
        for idx in range(1, len(sub)):
            acc += sub[idx - 1][0]
            diff = abs(total - 2.0 * acc)
            if diff < best_diff:
                best_diff = diff
                best_idx = idx
        left, right = sub[:best_idx], sub[best_idx:]
        for _, sym in left:
            lengths[sym] += 1
        for _, sym in right:
            lengths[sym] += 1
        split(left)
        split(right)

    split(items)
    return lengths


def expected_len(probs: list[float], lengths: dict[int, int]) -> float:
    return sum(p * lengths[i] for i, p in enumerate(probs))


def shannon_entropy(probs: list[float]) -> float:
    return -sum(p * math.log2(p) for p in probs if p > 0)


def sample_distribution(regime: str, rng: random.Random) -> list[float]:
    if regime == "near_uniform_16":
        raw = [rng.uniform(0.85, 1.15) for _ in range(16)]
    elif regime == "zipf_32":
        s = rng.uniform(1.05, 1.25)
        raw = [1.0 / ((i + 1) ** s) * rng.uniform(0.92, 1.08) for i in range(32)]
    elif regime == "skewed_adversarial_16":
        # Non-dyadic heavy head + flat tail where greedy top-down splits are suboptimal
        head = rng.uniform(0.32, 0.38)
        second = rng.uniform(0.16, 0.20)
        rem = 1.0 - head - second
        tail = [rng.uniform(0.7, 1.3) for _ in range(14)]
        t_sum = sum(tail)
        raw = [head, second] + [rem * x / t_sum for x in tail]
    else:
        raise ValueError(regime)
    total = sum(raw)
    return [x / total for x in raw]


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": None, "deterministic": True, "significant_p05": abs(mean_d) > 1e-12}
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "deterministic": False, "significant_p05": abs(t_stat) > T_CRIT_DF11}


def main() -> None:
    regimes = ["near_uniform_16", "zipf_32", "skewed_adversarial_16"]
    per_regime = {}

    for reg in regimes:
        sf_vals, huf_vals, fix_vals, ent_vals, gap_pcts = [], [], [], [], []
        for seed in SEEDS:
            rng = random.Random(seed)
            probs = sample_distribution(reg, rng)
            h_len = huffman_lengths(probs)
            sf_len = shannon_fano_lengths(probs)
            # Kraft inequality check
            assert sum(2.0 ** (-l) for l in h_len.values()) <= 1.0 + 1e-9
            assert sum(2.0 ** (-l) for l in sf_len.values()) <= 1.0 + 1e-9
            eh = expected_len(probs, h_len)
            esf = expected_len(probs, sf_len)
            efix = math.ceil(math.log2(len(probs)))
            ent = shannon_entropy(probs)
            assert eh <= esf + 1e-12, "Huffman optimality violated"
            huf_vals.append(eh)
            sf_vals.append(esf)
            fix_vals.append(float(efix))
            ent_vals.append(ent)
            gap_pcts.append(100.0 * (esf - eh) / eh)

        t_sf_huf = paired_t_df11(sf_vals, huf_vals)
        t_sf_fix = paired_t_df11(sf_vals, fix_vals)
        within_1pct = float(np.mean(gap_pcts)) <= 1.0
        beats_fixed = t_sf_fix["mean_diff"] < 0 and t_sf_fix["significant_p05"]
        per_regime[reg] = {
            "mean_entropy": float(np.mean(ent_vals)),
            "mean_huffman": float(np.mean(huf_vals)),
            "mean_shannon_fano": float(np.mean(sf_vals)),
            "mean_fixed": float(np.mean(fix_vals)),
            "mean_sf_overhead_vs_huffman_pct": float(np.mean(gap_pcts)),
            "max_sf_overhead_vs_huffman_pct": float(np.max(gap_pcts)),
            "paired_sf_minus_huffman": t_sf_huf,
            "paired_sf_minus_fixed": t_sf_fix,
            "within_1pct_of_huffman": within_1pct,
            "beats_fixed": beats_fixed,
        }

    all_within_1 = all(per_regime[r]["within_1pct_of_huffman"] for r in regimes)
    any_within_1 = any(per_regime[r]["within_1pct_of_huffman"] for r in regimes)
    all_beat_fixed = all(per_regime[r]["beats_fixed"] for r in regimes)
    if all_within_1 and all_beat_fixed:
        verdict = "成立"
    elif any_within_1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    results = {
        "project": "shannon-fano-vs-huffman-fixed-entropy-lab--gem61g4--p13",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_DF11,
        "hypothesis": "Top-down Shannon-Fano coding stays within <=1.0% average codeword length overhead of optimal Huffman coding while strictly beating Fixed-Length coding across near-uniform, Zipf-32, and skewed non-dyadic distributions.",
        "verdict": verdict,
        "per_regime": per_regime,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    x = np.arange(len(regimes))
    width = 0.19
    labels_pretty = ["Near-Uniform\n(16 syms)", "Zipf-32\n(s~1.15)", "Skewed Non-Dyadic\n(16 syms)"]
    series = [
        ("Shannon Entropy H(X)", [per_regime[r]["mean_entropy"] for r in regimes], "#64748b"),
        ("Huffman (Optimal)", [per_regime[r]["mean_huffman"] for r in regimes], "#2563eb"),
        ("Shannon-Fano", [per_regime[r]["mean_shannon_fano"] for r in regimes], "#f59e0b"),
        ("Fixed-Length", [per_regime[r]["mean_fixed"] for r in regimes], "#dc2626"),
    ]
    for idx, (name, vals, col) in enumerate(series):
        bars = ax.bar(x + (idx - 1.5) * width, vals, width, label=name, color=col, alpha=0.9)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.08, f"{v:.3f}", ha="center", va="bottom", fontsize=7.2)

    ax.set_ylabel("Expected Bits per Symbol (lower is better)")
    ax.set_title(f"Prefix Code Efficiency vs Entropy Bound (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels_pretty)
    ax.set_ylim(0, max(per_regime[r]["mean_fixed"] for r in regimes) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P13 DONE: verdict={verdict}")
    for r in regimes:
        p = per_regime[r]
        print(f"  {r}: H={p['mean_entropy']:.4f}, huf={p['mean_huffman']:.4f}, sf={p['mean_shannon_fano']:.4f} (+{p['mean_sf_overhead_vs_huffman_pct']:.2f}%), fix={p['mean_fixed']:.1f}, beat_fix={p['beats_fixed']}")


if __name__ == "__main__":
    main()
