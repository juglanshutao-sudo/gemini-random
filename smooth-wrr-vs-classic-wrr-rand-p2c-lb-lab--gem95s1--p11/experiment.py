#!/usr/bin/env python3
"""12-seed Exploratory R&D: Nginx Smooth WRR vs Classic WRR, Weighted Random & P2C (V3)."""
import json, math, os, random, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(951101, 951113))
T_CRIT = 2.201  # two-tailed df=11, alpha=0.05

VERDICT_EN = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Refuted",
}


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    m = statistics.mean(diffs)
    sd = statistics.stdev(diffs)
    t = m / (sd / math.sqrt(len(diffs))) if sd > 1e-12 else (999.0 if m > 0 else -999.0 if m < 0 else 0.0)
    return m, sd, t


def seq_swrr(weights, n):
    cw = [0] * len(weights)
    tot = sum(weights)
    out = []
    for _ in range(n):
        for i, w in enumerate(weights):
            cw[i] += w
        best = max(range(len(weights)), key=lambda i: cw[i])
        cw[best] -= tot
        out.append(best)
    return out


def seq_classic_wrr(weights, n):
    out = []
    while len(out) < n:
        for i, w in enumerate(weights):
            for _ in range(w):
                if len(out) < n:
                    out.append(i)
    return out


def seq_weighted_rand(weights, n, rng):
    tot = sum(weights)
    cdf = []
    acc = 0
    for w in weights:
        acc += w
        cdf.append(acc / tot)
    out = []
    for _ in range(n):
        u = rng.random()
        for i, c in enumerate(cdf):
            if u <= c:
                out.append(i)
                break
        else:
            out.append(len(weights) - 1)
    return out


def max_consecutive_run(seq, target=0):
    best = cur = 0
    for s in seq:
        if s == target:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return best


def interarrival_cv(seq, target=0):
    pos = [i for i, s in enumerate(seq) if s == target]
    gaps = [pos[i+1] - pos[i] for i in range(len(pos)-1)]
    if len(gaps) < 2:
        return 0.0
    return statistics.stdev(gaps) / statistics.mean(gaps)


def simulate_dynamic_queue(policy, weights, n_req, rng):
    k = len(weights)
    cw = [0] * k
    tot = sum(weights)
    wrr_idx, wrr_rem = 0, weights[0]
    free_at = [0.0] * k
    base_svc = [1.0 / w for w in weights]
    t = 0.0
    latencies = []
    for r in range(n_req):
        t += rng.expovariate(sum(weights) * 0.72)
        slow = 4.0 if (n_req * 0.3 <= r <= n_req * 0.6) else 1.0
        if policy == "swrr":
            for i, w in enumerate(weights):
                cw[i] += w
            chosen = max(range(k), key=lambda i: cw[i])
            cw[chosen] -= tot
        elif policy == "classic_wrr":
            chosen = wrr_idx
            wrr_rem -= 1
            if wrr_rem == 0:
                wrr_idx = (wrr_idx + 1) % k
                wrr_rem = weights[wrr_idx]
        elif policy == "wrand":
            u = rng.random() * tot
            acc = 0
            chosen = k - 1
            for i, w in enumerate(weights):
                acc += w
                if u <= acc:
                    chosen = i
                    break
        elif policy == "p2c":
            a, b = rng.sample(range(k), 2)
            wa = max(0.0, free_at[a] - t)
            wb = max(0.0, free_at[b] - t)
            chosen = a if wa <= wb else b
        svc = rng.expovariate(1.0 / (base_svc[chosen] * (slow if chosen == 0 else 1.0)))
        start = max(t, free_at[chosen])
        finish = start + svc
        free_at[chosen] = finish
        latencies.append(finish - t)
    latencies.sort()
    return latencies[int(0.95 * len(latencies))]


def main():
    # Regime 1: 12 distinct randomized skewed weight vectors (eliminating pseudo-replication)
    r1 = {m: [] for m in ("swrr", "classic_wrr", "wrand")}
    # Regime 2: 12 distinct randomized multi-tier weight vectors for inter-arrival CV on secondary backend
    r2 = {m: [] for m in ("swrr", "classic_wrr", "wrand")}
    # Regime 3: Dynamic Heterogeneous Queueing p95 latency (transient backend slowdown -> P2C beats static SWRR)
    r3 = {m: [] for m in ("swrr", "classic_wrr", "wrand", "p2c")}

    for idx, s in enumerate(SEEDS):
        rng = random.Random(s)
        # Distinct randomized skewed weight profile per seed (heaviest backend in [5, 11], others in [1, 3])
        w1 = [5 + (idx % 7) + rng.randint(0, 2), rng.randint(1, 2), rng.randint(1, 2), rng.randint(1, 2)]
        n = 700
        r1["swrr"].append(max_consecutive_run(seq_swrr(w1, n), 0))
        r1["classic_wrr"].append(max_consecutive_run(seq_classic_wrr(w1, n), 0))
        r1["wrand"].append(max_consecutive_run(seq_weighted_rand(w1, n, rng), 0))

        w2 = [6 + rng.randint(0, 4), 2 + rng.randint(0, 2), 1 + rng.randint(0, 1), 1]
        r2["swrr"].append(interarrival_cv(seq_swrr(w2, n), 1))
        r2["classic_wrr"].append(interarrival_cv(seq_classic_wrr(w2, n), 1))
        r2["wrand"].append(interarrival_cv(seq_weighted_rand(w2, n, rng), 1))

        w3 = [5, 2, 2, 1]
        for pol in r3:
            r3[pol].append(simulate_dynamic_queue(pol, w3, 800, random.Random(s * 17 + 3)))

    t_r1_cwrr = paired_t(r1["classic_wrr"], r1["swrr"])
    t_r1_wrand = paired_t(r1["wrand"], r1["swrr"])
    t_r2_cwrr = paired_t(r2["classic_wrr"], r2["swrr"])
    t_r3_p2c = paired_t(r3["swrr"], r3["p2c"])

    verdict = "有条件成立" if (t_r1_cwrr[2] > T_CRIT and t_r2_cwrr[2] > T_CRIT and t_r3_p2c[2] > T_CRIT) else "部分成立"
    results = {
        "seeds": SEEDS,
        "regime1_max_run": {k: {"mean": round(statistics.mean(v), 3), "std": round(statistics.stdev(v), 3)} for k, v in r1.items()},
        "regime2_interarrival_cv": {k: {"mean": round(statistics.mean(v), 4), "std": round(statistics.stdev(v), 4)} for k, v in r2.items()},
        "regime3_dynamic_p95_latency": {k: {"mean": round(statistics.mean(v), 3), "std": round(statistics.stdev(v), 3)} for k, v in r3.items()},
        "tests": {
            "r1_classic_vs_swrr_t": round(t_r1_cwrr[2], 3),
            "r1_wrand_vs_swrr_t": round(t_r1_wrand[2], 3),
            "r2_classic_vs_swrr_t": round(t_r2_cwrr[2], 3),
            "r3_swrr_vs_p2c_t": round(t_r3_p2c[2], 3),
            "t_crit_df11": T_CRIT
        },
        "verdict": verdict
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    cols = ["#2563eb", "#ef4444", "#f59e0b", "#10b981"]
    m1 = ["swrr", "classic_wrr", "wrand"]
    axes[0].bar(["Smooth WRR", "Classic WRR", "W-Random"], [results["regime1_max_run"][k]["mean"] for k in m1],
                yerr=[results["regime1_max_run"][k]["std"] for k in m1], capsize=4, color=cols[:3])
    axes[0].set_title("Regime 1: Max Burst Run (12 Distinct Profiles)")
    axes[0].set_ylabel("Max Consecutive Hits")

    axes[1].bar(["Smooth WRR", "Classic WRR", "W-Random"], [results["regime2_interarrival_cv"][k]["mean"] for k in m1],
                yerr=[results["regime2_interarrival_cv"][k]["std"] for k in m1], capsize=4, color=cols[:3])
    axes[1].set_title("Regime 2: Inter-Arrival CV (Lower=Better)")
    axes[1].set_ylabel("Coefficient of Variation")

    m3 = ["swrr", "classic_wrr", "wrand", "p2c"]
    axes[2].bar(["Smooth WRR", "Classic WRR", "W-Random", "P2C (Live)"], [results["regime3_dynamic_p95_latency"][k]["mean"] for k in m3],
                yerr=[results["regime3_dynamic_p95_latency"][k]["std"] for k in m3], capsize=4, color=cols)
    axes[2].set_title("Regime 3: Transient Slowdown p95 Latency")
    axes[2].set_ylabel("p95 Latency (s)")
    axes[2].tick_params(axis="x", labelsize=8)
    fig.suptitle(f"Smooth WRR vs Classic WRR, Weighted Random & P2C (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    print("P11 DONE (V3):", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
