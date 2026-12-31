#!/usr/bin/env python3
"""Exploratory R&D (P12): Flajolet-Martin (PCSA) Sketch vs Linear Counting, KMV & Exact Distinct."""
import hashlib, json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7321, 7333))  # 12 seeds
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}

PHI = 0.77351  # Flajolet-Martin PCSA bias constant

def hash64(seed, x):
    h = hashlib.blake2b(f"{seed}:{x}".encode(), digest_size=8).digest()
    return int.from_bytes(h, "little")

def trailing_zeros(v, bits=32):
    if v == 0:
        return bits
    tz = 0
    while (v & 1) == 0 and tz < bits:
        v >>= 1
        tz += 1
    return tz

def pcsa_estimate(stream, seed, m=64):
    # m bitmaps of 32 bits => 256 bytes
    bitmaps = [0] * m
    mask = m - 1
    shift = int(math.log2(m))
    for x in stream:
        hv = hash64(seed, x)
        idx = hv & mask
        rho = trailing_zeros(hv >> shift, 32)
        bitmaps[idx] |= (1 << rho)
    r_sum = 0
    for bm in bitmaps:
        r = 0
        while (bm >> r) & 1:
            r += 1
        r_sum += r
    return (m / PHI) * (2.0 ** (r_sum / m)), m * 4  # bytes

def linear_counting_estimate(stream, seed, m_bits=2048):
    # 2048 bits => 256 bytes (iso-memory with PCSA m=64*32b)
    bits = bytearray(m_bits // 8)
    for x in stream:
        pos = hash64(seed, x) % m_bits
        bits[pos >> 3] |= (1 << (pos & 7))
    ones = sum(b.bit_count() for b in bits)
    zeros = m_bits - ones
    if zeros == 0:
        return float(m_bits * math.log(m_bits)), m_bits // 8, True  # saturated fallback
    return -m_bits * math.log(zeros / m_bits), m_bits // 8, False

def kmv_estimate(stream, seed, k=32):
    # k=32 uint64 hashes => 256 bytes (iso-memory!)
    import heapq
    heap = []
    seen = set()
    for x in stream:
        hv = hash64(seed, x)
        u = hv / float(1 << 64)
        if u in seen:
            continue
        if len(heap) < k:
            heapq.heappush(heap, -u)
            seen.add(u)
        elif u < -heap[0]:
            old = -heapq.heapreplace(heap, -u)
            seen.discard(old)
            seen.add(u)
    if len(heap) < k:
        return float(len(heap)), k * 8
    return (k - 1) / (-heap[0]), k * 8

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return mean_d, t_val, abs(t_val) > T_CRIT

def main():
    # 3 cardinality regimes under identical 256-byte memory budget
    regimes = [
        ("low_card_500", 500, 3000),
        ("mid_card_4000", 4000, 12000),
        ("high_card_25000", 25000, 40000),
    ]
    out = {"seeds": SEEDS, "memory_budget_bytes": 256, "t_crit": T_CRIT, "regimes": {}}

    for rname, n_dist, n_events in regimes:
        errs = {"PCSA": [], "LinearCounting": [], "KMV": [], "Exact": []}
        lc_sat_count = 0
        for seed in SEEDS:
            rng = random.Random(seed)
            # Generate stream with exact n_dist unique elements
            base_elems = list(range(n_dist))
            stream = base_elems + [rng.randrange(n_dist) for _ in range(n_events - n_dist)]
            rng.shuffle(stream)
            exact = len(set(stream))
            assert exact == n_dist
            est_pcsa, b1 = pcsa_estimate(stream, seed, m=64)
            est_lc, b2, lc_sat = linear_counting_estimate(stream, seed, m_bits=2048)
            if lc_sat:
                lc_sat_count += 1
            est_kmv, b3 = kmv_estimate(stream, seed, k=32)
            assert b1 == b2 == b3 == 256
            errs["PCSA"].append(abs(est_pcsa - exact) / exact * 100.0)
            errs["LinearCounting"].append(abs(est_lc - exact) / exact * 100.0)
            errs["KMV"].append(abs(est_kmv - exact) / exact * 100.0)
            errs["Exact"].append(0.0)

        summary = {
            k: {"mean_rel_err_pct": round(float(np.mean(v)), 2), "std_rel_err_pct": round(float(np.std(v, ddof=1)), 2)}
            for k, v in errs.items()
        }
        md_lc, t_lc, sig_lc = paired_t(errs["PCSA"], errs["LinearCounting"])
        md_kmv, t_kmv, sig_kmv = paired_t(errs["PCSA"], errs["KMV"])
        out["regimes"][rname] = {
            "true_distinct": n_dist,
            "linear_counting_saturated_seeds": lc_sat_count,
            "summary": summary,
            "pcsa_vs_lc": {"mean_diff_pct": round(md_lc, 2), "t_stat": round(t_lc, 3), "significant": sig_lc},
            "pcsa_vs_kmv": {"mean_diff_pct": round(md_kmv, 2), "t_stat": round(t_kmv, 3), "significant": sig_kmv},
            "pcsa_beats_lc": bool(md_lc < 0 and sig_lc),
        }

    # Hypothesis: At fixed 256B memory, PCSA beats Linear Counting across all 3 cardinality regimes
    lc_wins = [r for r, _, _ in regimes if out["regimes"][r]["pcsa_beats_lc"]]
    if len(lc_wins) == len(regimes):
        verdict = "成立"
    elif len(lc_wins) >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict
    out["pcsa_beats_lc_regimes"] = lc_wins

    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=150)
    algos = ["PCSA", "LinearCounting", "KMV"]
    colors = ["#2563eb", "#ef4444", "#10b981"]
    titles = ["Low Card (D=500, 256B)", "Mid Card (D=4000, 256B)", "High Card (D=25000, 256B)"]
    for ax, (rname, _, _), title in zip(axes, regimes, titles):
        means = [out["regimes"][rname]["summary"][a]["mean_rel_err_pct"] for a in algos]
        stds = [out["regimes"][rname]["summary"][a]["std_rel_err_pct"] for a in algos]
        lower_err = [min(m, s) for m, s in zip(means, stds)]
        bars = ax.bar(range(len(algos)), means, yerr=[lower_err, stds], capsize=4, color=colors, alpha=0.88)
        ax.set_xticks(range(len(algos)))
        ax.set_xticklabels(["FM-PCSA", "LinearCount", "KMV (k=32)"], fontsize=9.5)
        ax.set_ylabel("Relative Error (%)")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, max(ymax * 1.26, 5.0))
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03 + 0.3, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P12 Iso-Memory (256B) Distinct Counting (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12 DONE | verdict={verdict} | pcsa_beats_lc={lc_wins}")
    for rname, _, _ in regimes:
        print(" ", rname, out["regimes"][rname]["pcsa_vs_lc"], {k: v["mean_rel_err_pct"] for k, v in out["regimes"][rname]["summary"].items()})

if __name__ == "__main__":
    main()
