#!/usr/bin/env python3
"""Exploratory R&D (P11): Walker's Alias Method vs Binary Search CDF, Linear Scan & Rejection Sampling."""
import bisect, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [11410 + i for i in range(12)]
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = sum(d) / n
    var_d = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_val, "df": n - 1, "t_crit": T_CRIT_11, "significant": abs(t_val) > T_CRIT_11}

def median_time_ms(fn, reps=3):
    vals = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        vals.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(vals)

def make_zipf(k, s):
    w = [1.0 / ((i + 1) ** s) for i in range(k)]
    tot = sum(w)
    return [x / tot for x in w]

def build_alias(probs):
    n = len(probs)
    scaled = [p * n for p in probs]
    prob = [0.0] * n
    alias = [0] * n
    small = [i for i, v in enumerate(scaled) if v < 1.0]
    large = [i for i, v in enumerate(scaled) if v >= 1.0]
    while small and large:
        s = small.pop()
        l = large.pop()
        prob[s] = scaled[s]
        alias[s] = l
        scaled[l] = (scaled[l] + scaled[s]) - 1.0
        if scaled[l] < 1.0:
            small.append(l)
        else:
            large.append(l)
    for g in large:
        prob[g] = 1.0
    for s in small:
        prob[s] = 1.0
    return prob, alias

def sample_alias(prob, alias, n_draws, rng):
    n = len(prob)
    out = [0] * n_draws
    rand = rng.random
    for i in range(n_draws):
        u = rand() * n
        idx = int(u)
        if idx >= n:
            idx = n - 1
        out[i] = idx if (u - idx) < prob[idx] else alias[idx]
    return out

def build_cdf(probs):
    cdf = []
    acc = 0.0
    for p in probs:
        acc += p
        cdf.append(acc)
    cdf[-1] = 1.0
    return cdf

def sample_binary_cdf(cdf, n_draws, rng):
    rand = rng.random
    bl = bisect.bisect_left
    return [bl(cdf, rand()) for _ in range(n_draws)]

def sample_linear_cdf(cdf, n_draws, rng):
    rand = rng.random
    out = [0] * n_draws
    for i in range(n_draws):
        u = rand()
        j = 0
        while cdf[j] < u:
            j += 1
        out[i] = j
    return out

def sample_rejection(probs, n_draws, rng):
    n = len(probs)
    pmax = max(probs)
    rand = rng.random
    out = [0] * n_draws
    for i in range(n_draws):
        while True:
            idx = int(rand() * n)
            if idx >= n:
                idx = n - 1
            if rand() * pmax <= probs[idx]:
                out[i] = idx
                break
    return out

def verify_distribution():
    probs = make_zipf(16, 1.1)
    prob, alias = build_alias(probs)
    cdf = build_cdf(probs)
    draws = 60000
    for name, samples in [
        ("alias", sample_alias(prob, alias, draws, random.Random(42))),
        ("binary_cdf", sample_binary_cdf(cdf, draws, random.Random(42))),
        ("linear_cdf", sample_linear_cdf(cdf, draws, random.Random(42))),
        ("rejection", sample_rejection(probs, draws, random.Random(42))),
    ]:
        counts = [0] * len(probs)
        for x in samples:
            counts[x] += 1
        tvd = 0.5 * sum(abs(counts[i] / draws - probs[i]) for i in range(len(probs)))
        assert tvd < 0.01, f"{name} TVD too large: {tvd}"

def safe_yerr(means, stds, log_scale=False):
    if log_scale:
        lo = [min(s, m * 0.85) for m, s in zip(means, stds)]
    else:
        lo = [min(s, m) for m, s in zip(means, stds)]
    return [lo, stds]

def main():
    verify_distribution()
    # Scenario A: Large K=512, Zipf s=1.2, high draws M=24000 (amortized regime)
    # Scenario B: Large K=512, Zipf s=1.2, tiny draws M=25 repeated 40x (one-shot / rebuild regime where Alias O(K) build hurts)
    # Scenario C: Sweep K in [16, 64, 256, 1024] at M=4000 across all 12 seeds
    probs_512 = make_zipf(512, 1.2)
    # Warmup to stabilize interpreter/caches
    pr_w, al_w = build_alias(probs_512)
    sample_alias(pr_w, al_w, 2000, random.Random(1))
    cdf_w = build_cdf(probs_512)
    sample_binary_cdf(cdf_w, 2000, random.Random(1))
    sample_linear_cdf(cdf_w, 2000, random.Random(1))
    sample_rejection(probs_512, 2000, random.Random(1))

    res_high = {"alias": [], "binary_cdf": [], "linear_cdf": [], "rejection": []}
    res_oneshot = {"alias": [], "binary_cdf": []}

    for seed in SEEDS:
        res_high["alias"].append(median_time_ms(lambda s=seed: sample_alias(*build_alias(probs_512), 24000, random.Random(s))))
        res_high["binary_cdf"].append(median_time_ms(lambda s=seed: sample_binary_cdf(build_cdf(probs_512), 24000, random.Random(s))))
        res_high["linear_cdf"].append(median_time_ms(lambda s=seed: sample_linear_cdf(build_cdf(probs_512), 24000, random.Random(s))))
        res_high["rejection"].append(median_time_ms(lambda s=seed: sample_rejection(probs_512, 24000, random.Random(s))))

        def run_oneshot_alias(s=seed):
            for r in range(40):
                pr, al = build_alias(probs_512)
                sample_alias(pr, al, 25, random.Random(s + r))
        def run_oneshot_bin(s=seed):
            for r in range(40):
                cdf = build_cdf(probs_512)
                sample_binary_cdf(cdf, 25, random.Random(s + r))
        res_oneshot["alias"].append(median_time_ms(run_oneshot_alias))
        res_oneshot["binary_cdf"].append(median_time_ms(run_oneshot_bin))

    k_sweep = [16, 64, 256, 1024]
    sweep_means = {m: [] for m in ("alias", "binary_cdf", "linear_cdf", "rejection")}
    sweep_stds = {m: [] for m in ("alias", "binary_cdf", "linear_cdf", "rejection")}
    for k in k_sweep:
        pk = make_zipf(k, 1.1)
        for m in sweep_means:
            vals = []
            for seed in SEEDS:
                if m == "alias":
                    t_ms = median_time_ms(lambda s=seed, p=pk: sample_alias(*build_alias(p), 4000, random.Random(s)), reps=3)
                elif m == "binary_cdf":
                    t_ms = median_time_ms(lambda s=seed, p=pk: sample_binary_cdf(build_cdf(p), 4000, random.Random(s)), reps=3)
                elif m == "linear_cdf":
                    t_ms = median_time_ms(lambda s=seed, p=pk: sample_linear_cdf(build_cdf(p), 4000, random.Random(s)), reps=3)
                else:
                    t_ms = median_time_ms(lambda s=seed, p=pk: sample_rejection(p, 4000, random.Random(s)), reps=3)
                vals.append(t_ms)
            sweep_means[m].append(sum(vals) / len(vals))
            sweep_stds[m].append(float(np.std(vals, ddof=1)))

    t_alias_vs_bin_high = paired_t(res_high["binary_cdf"], res_high["alias"])
    t_alias_vs_bin_oneshot = paired_t(res_oneshot["binary_cdf"], res_oneshot["alias"])
    t_alias_vs_lin_high = paired_t(res_high["linear_cdf"], res_high["alias"])
    mean_high = {k: sum(v) / len(v) for k, v in res_high.items()}
    mean_oneshot = {k: sum(v) / len(v) for k, v in res_oneshot.items()}

    alias_beats_bin_high = mean_high["alias"] < mean_high["binary_cdf"] and t_alias_vs_bin_high["significant"]
    alias_beats_bin_oneshot = mean_oneshot["alias"] < mean_oneshot["binary_cdf"] and t_alias_vs_bin_oneshot["significant"]
    if alias_beats_bin_high and alias_beats_bin_oneshot:
        verdict = "成立"
    elif alias_beats_bin_high and not alias_beats_bin_oneshot:
        verdict = "有条件成立"
    elif (mean_high["alias"] < mean_high["linear_cdf"]) and (mean_high["alias"] < mean_high["rejection"]):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "seeds": SEEDS,
        "verdict": verdict,
        "high_draw_K512_M24000_ms": {k: {"mean": mean_high[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in res_high.items()},
        "oneshot_K512_M25x40_ms": {k: {"mean": mean_oneshot[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in res_oneshot.items()},
        "paired_t_bin_minus_alias_high": t_alias_vs_bin_high,
        "paired_t_bin_minus_alias_oneshot": t_alias_vs_bin_oneshot,
        "paired_t_lin_minus_alias_high": t_alias_vs_lin_high,
        "k_sweep": {"K": k_sweep, "means_ms": sweep_means, "stds_ms": sweep_stds}
    }
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.5), dpi=140)
    labels = ["Alias", "Binary CDF", "Linear CDF", "Rejection"]
    keys = ["alias", "binary_cdf", "linear_cdf", "rejection"]
    means = [mean_high[k] for k in keys]
    stds = [float(np.std(res_high[k], ddof=1)) for k in keys]
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    axes[0].bar(labels, means, yerr=safe_yerr(means, stds, log_scale=True), capsize=4, color=colors, alpha=0.88)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Total Time (ms, log scale)")
    axes[0].set_title("A. High-Draw Regime (K=512, M=24000)")
    axes[0].grid(axis="y", alpha=0.3)

    m_os = [mean_oneshot["alias"], mean_oneshot["binary_cdf"]]
    s_os = [float(np.std(res_oneshot["alias"], ddof=1)), float(np.std(res_oneshot["binary_cdf"], ddof=1))]
    axes[1].bar(["Alias (O(K) build)", "Binary CDF"], m_os, yerr=safe_yerr(m_os, s_os), capsize=4, color=["#2563eb", "#10b981"], alpha=0.88)
    axes[1].set_ylim(bottom=0)
    axes[1].set_ylabel("Total Time (ms)")
    axes[1].set_title("B. One-Shot Regime (40x Rebuild, M=25)")
    axes[1].grid(axis="y", alpha=0.3)

    for kname, lab, col in zip(keys, labels, colors):
        axes[2].errorbar(k_sweep, sweep_means[kname], yerr=safe_yerr(sweep_means[kname], sweep_stds[kname], log_scale=True),
                         marker="o", capsize=3, label=lab, color=col, linewidth=2)
    axes[2].set_xscale("log", base=2)
    axes[2].set_yscale("log")
    axes[2].set_xlabel("Support Size K (log2)")
    axes[2].set_ylabel("Time for M=4000 (ms, log)")
    axes[2].set_title("C. Scaling Across K (12 Seeds, Zipf s=1.1)")
    axes[2].legend(fontsize=8)
    axes[2].grid(True, alpha=0.3)

    fig.suptitle(f"P11: Walker Alias vs Binary CDF / Linear / Rejection (12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"), dpi=140)
    plt.close()
    print(f"P11_DONE verdict={verdict} high_alias={mean_high['alias']:.2f}ms high_bin={mean_high['binary_cdf']:.2f}ms oneshot_alias={mean_oneshot['alias']:.2f}ms oneshot_bin={mean_oneshot['binary_cdf']:.2f}ms")

if __name__ == "__main__":
    main()
