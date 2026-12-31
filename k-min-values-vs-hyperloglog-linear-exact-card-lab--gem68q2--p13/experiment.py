#!/usr/bin/env python3
"""12-seed reproducible benchmark: K-Min Values (KMV) vs HyperLogLog vs LinearCounting vs ExactSet at 2048 bytes."""
import heapq
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(100, 112))
BUDGET_BYTES = 2048
CARDINALITIES = [500, 5000, 50000]
T_CRIT_DF11 = 2.201


def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 6),
        "std_diff": round(math.sqrt(max(var_d, 0.0)), 6),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant_005": abs(t_stat) > T_CRIT_DF11,
    }


def hash64(seed: int, x: int) -> int:
    # Fast deterministic 64-bit SplitMix64 hash
    z = (x + 0x9E3779B97F4A7C15 + seed * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


def estimate_kmv(hashes, k=256):
    # Max-heap of k smallest 64-bit hashes (stored negated)
    seen = set()
    heap = []
    for h in hashes:
        if h in seen:
            continue
        if len(heap) < k:
            heapq.heappush(heap, -h)
            seen.add(h)
        elif h < -heap[0]:
            removed = -heapq.heapreplace(heap, -h)
            seen.remove(removed)
            seen.add(h)
    if len(heap) < k:
        return float(len(heap))
    kth = (-heap[0]) / float(1 << 64)
    return (k - 1) / kth


def estimate_hll(hashes, p=11):
    # m = 2^11 = 2048 1-byte registers = 2048 bytes
    m = 1 << p
    regs = [0] * m
    mask = m - 1
    shift = 64 - p
    for h in hashes:
        idx = h & mask
        w = h >> p
        # Leading zeros in remaining (64-p) bits + 1
        rho = (shift - w.bit_length()) + 1 if w else (shift + 1)
        if rho > regs[idx]:
            regs[idx] = rho
    alpha = 0.7213 / (1.0 + 1.079 / m)
    est = alpha * m * m / sum(2.0 ** (-r) for r in regs)
    if est <= 2.5 * m:
        zeros = regs.count(0)
        if zeros > 0:
            est = m * math.log(m / zeros)
    return est


def estimate_linear_counting(hashes, m_bits=16384):
    # 2048 bytes = 16384 bits
    bits = bytearray(m_bits // 8)
    for h in hashes:
        pos = h % m_bits
        bits[pos >> 3] |= 1 << (pos & 7)
    ones = sum(bin(b).count("1") for b in bits)
    zeros = m_bits - ones
    if zeros == 0:
        # Saturated fallback: -m * ln(0.5/m)
        return m_bits * math.log(2.0 * m_bits)
    return -m_bits * math.log(zeros / m_bits)


def main():
    algos = ["KMV", "HyperLogLog", "LinearCounting", "ExactSet"]
    errors = {n: {a: [] for a in algos} for n in CARDINALITIES}

    for seed in SEEDS:
        for n in CARDINALITIES:
            # Generate stream with duplicates (1.33x length, exact n distinct items)
            hashes = [hash64(seed, i) for i in range(n)]
            hashes.extend(hashes[: n // 3])
            e_kmv = estimate_kmv(hashes, k=256)
            e_hll = estimate_hll(hashes, p=11)
            e_lc = estimate_linear_counting(hashes, m_bits=BUDGET_BYTES * 8)
            e_ex = float(len(set(hashes)))
            for name, est in (("KMV", e_kmv), ("HyperLogLog", e_hll), ("LinearCounting", e_lc), ("ExactSet", e_ex)):
                errors[n][name].append(abs(est - n) / n)

    summary = {}
    for n in CARDINALITIES:
        summary[str(n)] = {}
        for a in algos:
            xs = errors[n][a]
            m = sum(xs) / len(xs)
            s = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
            summary[str(n)][a] = {"mean_rel_err": round(m, 5), "std_rel_err": round(s, 5)}

    t_kmv_vs_lc_50k = paired_ttest(errors[50000]["KMV"], errors[50000]["LinearCounting"])
    t_kmv_vs_hll_50k = paired_ttest(errors[50000]["KMV"], errors[50000]["HyperLogLog"])
    ratio_kmv_hll_50k = summary["50000"]["KMV"]["mean_rel_err"] / max(summary["50000"]["HyperLogLog"]["mean_rel_err"], 1e-9)

    cond1 = t_kmv_vs_lc_50k["significant_005"] and t_kmv_vs_lc_50k["mean_diff"] < 0
    cond2 = ratio_kmv_hll_50k <= 2.0
    if cond1 and cond2:
        verdict = "成立"
    elif cond1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "experiment": "KMV (k=256) vs HyperLogLog (m=2048) vs LinearCounting (16384b) vs ExactSet at 2048B budget (12 seeds)",
        "budget_bytes": BUDGET_BYTES,
        "seeds": SEEDS,
        "summary": summary,
        "metrics": {
            "kmv_vs_hll_err_ratio_50k": round(ratio_kmv_hll_50k, 3),
        },
        "paired_tests": {
            "kmv_vs_lc_50k": t_kmv_vs_lc_50k,
            "kmv_vs_hll_50k": t_kmv_vs_hll_50k,
        },
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    colors = {"KMV": "#2563eb", "HyperLogLog": "#10b981", "LinearCounting": "#ef4444", "ExactSet": "#64748b"}
    offsets = {"KMV": -0.07, "HyperLogLog": 0.0, "LinearCounting": 0.07}
    xs_base = list(range(len(CARDINALITIES)))
    for a in ("KMV", "HyperLogLog", "LinearCounting"):
        ys = [summary[str(n)][a]["mean_rel_err"] * 100 for n in CARDINALITIES]
        es = [summary[str(n)][a]["std_rel_err"] * 100 for n in CARDINALITIES]
        axes[0].errorbar([x + offsets[a] for x in xs_base], ys, yerr=es, marker="o", capsize=4, linewidth=2, label=a, color=colors[a])
    axes[0].set_xticks(xs_base)
    axes[0].set_xticklabels([str(n) for n in CARDINALITIES])
    axes[0].set_title("Relative Error Across Cardinalities (2048 B Budget)", fontsize=10.5, fontweight="bold", pad=10)
    axes[0].set_xlabel("True Distinct Cardinality N", fontsize=9.5)
    axes[0].set_ylabel("Mean Relative Error % (± SD)", fontsize=9.5)
    axes[0].grid(linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8.5)

    names50 = ["KMV", "HyperLogLog", "LinearCounting", "ExactSet"]
    vals50 = [summary["50000"][a]["mean_rel_err"] * 100 for a in names50]
    errs50 = [summary["50000"][a]["std_rel_err"] * 100 for a in names50]
    bars = axes[1].bar(names50, vals50, yerr=errs50, capsize=4, color=[colors[a] for a in names50], edgecolor="#1e293b", linewidth=0.8)
    axes[1].set_title("High-Cardinality Regime (N = 50,000, 12 Seeds)", fontsize=10.5, fontweight="bold", pad=10)
    axes[1].set_ylabel("Mean Relative Error % (± SD)", fontsize=9.5)
    top50 = max(v + e for v, e in zip(vals50, errs50))
    axes[1].set_ylim(0, top50 * 1.18 + 0.8)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, e in zip(bars, vals50, errs50):
        axes[1].text(b.get_x() + b.get_width()/2, v + e + top50*0.03 + 0.15, f"{v:.2f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"Cardinality Estimators at Equal 2048 B Memory | KMV/HLL Ratio@50k = {ratio_kmv_hll_50k:.2f}x", fontsize=11.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict} KMV@50k={summary['50000']['KMV']['mean_rel_err']*100:.2f}% HLL@50k={summary['50000']['HyperLogLog']['mean_rel_err']*100:.2f}% LC@50k={summary['50000']['LinearCounting']['mean_rel_err']*100:.2f}% ratio={ratio_kmv_hll_50k:.2f}x")


if __name__ == "__main__":
    main()
