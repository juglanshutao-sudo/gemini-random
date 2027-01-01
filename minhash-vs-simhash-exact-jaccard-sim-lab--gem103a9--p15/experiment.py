#!/usr/bin/env python3
"""Exploratory R&D: MinHash (k=128, k=32) vs 64-bit SimHash vs Exact Jaccard Set Similarity."""
import hashlib, json, math, random, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10301, 10313))
T_CRIT_11 = 2.201
N_PAIRS = 250
VOCAB = 1500
LARGE_P = (1 << 61) - 1

def paired_t_stat(a, b):
    diffs = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    t_val = mean_d / (sd / math.sqrt(len(diffs))) if sd > 1e-15 else 0.0
    return mean_d, sd, float(t_val)

def make_minhash_params(k, rng):
    return [(rng.randrange(1, LARGE_P), rng.randrange(0, LARGE_P)) for _ in range(k)]

def minhash_sig(tokens, params):
    return [min(((a * t + b) % LARGE_P) for t in tokens) for a, b in params]

def simhash64(tokens, token_hashes):
    acc = [0] * 64
    for t in tokens:
        h = token_hashes[t]
        for bit in range(64):
            acc[bit] += 1 if ((h >> bit) & 1) else -1
    out = 0
    for bit in range(64):
        if acc[bit] >= 0:
            out |= (1 << bit)
    return out

def main():
    methods = ["MinHash_128", "MinHash_32", "SimHash_64_Proxy"]
    maes = {m: [] for m in methods}
    rmses = {m: [] for m in methods}
    # Also store per-pair scatter from seed 0 for clean visual calibration plot
    scatter = {m: ([], []) for m in methods}

    for s_idx, seed in enumerate(SEEDS):
        rng = random.Random(seed)
        mh128_p = make_minhash_params(128, rng)
        mh32_p = mh128_p[:32]
        token_hashes = [int.from_bytes(hashlib.blake2b(f"{seed}:{t}".encode(), digest_size=8).digest(), "little")
                        for t in range(VOCAB)]

        e128, e32, esh = [], [], []
        for _ in range(N_PAIRS):
            sz = rng.randint(60, 120)
            shared_frac = rng.uniform(0.1, 0.95)
            n_shared = max(1, int(sz * shared_frac))
            base = rng.sample(range(VOCAB), sz)
            shared = set(base[:n_shared])
            rem_pool = list(set(range(VOCAB)) - shared)
            a_set = shared | set(rng.sample(rem_pool, sz - n_shared))
            b_set = shared | set(rng.sample(rem_pool, sz - n_shared))

            exact_j = len(a_set & b_set) / len(a_set | b_set)

            sa128, sb128 = minhash_sig(a_set, mh128_p), minhash_sig(b_set, mh128_p)
            j128 = sum(1 for x, y in zip(sa128, sb128) if x == y) / 128.0
            j32 = sum(1 for x, y in zip(sa128[:32], sb128[:32]) if x == y) / 32.0

            sha, shb = simhash64(a_set, token_hashes), simhash64(b_set, token_hashes)
            ham = (sha ^ shb).bit_count()
            # Unbiased cosine estimate from SimHash angle: cos(pi * ham / 64), converted to Jaccard for equal-size sets: cos / (2 - cos)
            cos_est = max(0.0, math.cos(math.pi * ham / 64.0))
            j_sim = cos_est / (2.0 - cos_est) if cos_est < 2.0 else 1.0

            e128.append(abs(j128 - exact_j))
            e32.append(abs(j32 - exact_j))
            esh.append(abs(j_sim - exact_j))
            if s_idx == 0:
                scatter["MinHash_128"][0].append(exact_j); scatter["MinHash_128"][1].append(j128)
                scatter["MinHash_32"][0].append(exact_j); scatter["MinHash_32"][1].append(j32)
                scatter["SimHash_64_Proxy"][0].append(exact_j); scatter["SimHash_64_Proxy"][1].append(j_sim)

        maes["MinHash_128"].append(float(np.mean(e128)))
        maes["MinHash_32"].append(float(np.mean(e32)))
        maes["SimHash_64_Proxy"].append(float(np.mean(esh)))
        rmses["MinHash_128"].append(float(math.sqrt(np.mean(np.square(e128)))))
        rmses["MinHash_32"].append(float(math.sqrt(np.mean(np.square(e32)))))
        rmses["SimHash_64_Proxy"].append(float(math.sqrt(np.mean(np.square(esh)))))

    summary = {m: {
        "mean_mae": float(np.mean(maes[m])), "std_mae": float(np.std(maes[m], ddof=1)),
        "mean_rmse": float(np.mean(rmses[m])), "per_seed_mae": maes[m]
    } for m in methods}

    comps = {}
    for other in ("MinHash_32", "SimHash_64_Proxy"):
        md, sd, tv = paired_t_stat(maes["MinHash_128"], maes[other])
        comps[f"MinHash128_vs_{other}"] = {
            "mean_diff_mae": md, "std_diff": sd, "t_stat": tv, "df": len(SEEDS) - 1,
            "t_crit": T_CRIT_11, "significant": abs(tv) > T_CRIT_11
        }

    beats_all = all(c["mean_diff_mae"] < 0 and c["significant"] for c in comps.values())
    verdict = "成立" if beats_all else "已否证"

    results = {
        "experiment": "MinHash (k=128, k=32) vs 64-bit SimHash vs Exact Jaccard Similarity",
        "seeds": SEEDS, "n_pairs": N_PAIRS, "vocab": VOCAB,
        "hypothesis": "128-signature MinHash achieves statistically significantly lower Jaccard estimation MAE than both 32-signature MinHash and 64-bit SimHash (with cosine-to-Jaccard mapping) across 12 random seeds (|t| > 2.201, df=11).",
        "failure_criterion": "Falsified if MinHash_128 fails to significantly beat both MinHash_32 and SimHash_64_Proxy in MAE.",
        "verdict": verdict,
        "summary": summary,
        "comparisons": comps,
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)
    # Left: Bar chart of MAE
    labels = ["MinHash\n(k=128)", "MinHash\n(k=32)", "SimHash\n(64-bit)"]
    colors = ["#2563eb", "#059669", "#dc2626"]
    means = [summary[m]["mean_mae"] for m in methods]
    stds = [summary[m]["std_mae"] for m in methods]
    x = np.arange(len(methods))
    bars = axes[0].bar(x, means, yerr=stds, capsize=4, color=colors, alpha=0.88, width=0.52)
    axes[0].set_xticks(x); axes[0].set_xticklabels(labels, fontsize=9.5)
    axes[0].set_ylabel("Jaccard Estimation MAE (12 seeds)", fontsize=9)
    axes[0].set_title("Mean Absolute Error vs Exact Jaccard", fontsize=10.5, fontweight="bold")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    ymax = max(m + sd for m, sd in zip(means, stds))
    axes[0].set_ylim(0, ymax * 1.20)
    for b, m, sd in zip(bars, means, stds):
        axes[0].text(b.get_x() + b.get_width()/2, m + sd + ymax*0.025, f"{m:.4f}", ha="center", va="bottom", fontsize=8.5)

    # Right: Calibration scatter (seed 10301)
    axes[1].plot([0, 1], [0, 1], "k--", lw=1.2, alpha=0.6, label="Exact y = x")
    axes[1].scatter(scatter["SimHash_64_Proxy"][0], scatter["SimHash_64_Proxy"][1], s=14, alpha=0.35, color="#dc2626", label="SimHash (64-bit)")
    axes[1].scatter(scatter["MinHash_128"][0], scatter["MinHash_128"][1], s=14, alpha=0.55, color="#2563eb", label="MinHash (k=128)")
    axes[1].set_xlabel("Exact Jaccard Similarity", fontsize=9)
    axes[1].set_ylabel("Estimated Jaccard Similarity", fontsize=9)
    axes[1].set_title("Calibration Scatter (Seed 10301)", fontsize=10.5, fontweight="bold")
    axes[1].legend(fontsize=8.5, loc="upper left")
    axes[1].grid(True, linestyle="--", alpha=0.3)

    fig.suptitle(f"Set Similarity Sketching ({N_PAIRS} pairs/seed, 12 seeds)  |  Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 DONE | verdict={verdict} | MH128={summary['MinHash_128']['mean_mae']:.4f} MH32={summary['MinHash_32']['mean_mae']:.4f} SimHash={summary['SimHash_64_Proxy']['mean_mae']:.4f} t(MH128-SH)={comps['MinHash128_vs_SimHash_64_Proxy']['t_stat']:+.2f}")

if __name__ == "__main__":
    main()
