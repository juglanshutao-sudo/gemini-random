#!/usr/bin/env python3
"""Exploratory R&D (P12): Brent Exponential Cycle Detection vs Floyd Tortoise-Hare vs HashSet (V3)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(200, 212))
T_CRIT = 2.201


def make_rho(mu, lam):
    total = mu + lam
    return list(range(1, total)) + [mu]


def floyd_detect(nxt, x0=0):
    evals = 0
    tortoise = nxt[x0]; evals += 1
    hare = nxt[nxt[x0]]; evals += 2
    while tortoise != hare:
        tortoise = nxt[tortoise]; evals += 1
        hare = nxt[nxt[hare]]; evals += 2
    mu = 0
    tortoise = x0
    while tortoise != hare:
        tortoise = nxt[tortoise]; hare = nxt[hare]; evals += 2
        mu += 1
    lam = 1
    hare = nxt[tortoise]; evals += 1
    while tortoise != hare:
        hare = nxt[hare]; evals += 1
        lam += 1
    return mu, lam, evals, 2


def brent_detect(nxt, x0=0):
    evals = 0
    power = lam = 1
    tortoise = x0
    hare = nxt[x0]; evals += 1
    while tortoise != hare:
        if power == lam:
            tortoise = hare
            power *= 2
            lam = 0
        hare = nxt[hare]; evals += 1
        lam += 1
    tortoise = hare = x0
    for _ in range(lam):
        hare = nxt[hare]; evals += 1
    mu = 0
    while tortoise != hare:
        tortoise = nxt[tortoise]; hare = nxt[hare]; evals += 2
        mu += 1
    return mu, lam, evals, 2


def hashset_detect(nxt, x0=0):
    seen = {}
    cur = x0
    step = 0
    evals = 0
    while cur not in seen:
        seen[cur] = step
        cur = nxt[cur]; evals += 1
        step += 1
    mu = seen[cur]
    lam = step - mu
    return mu, lam, evals, len(seen)


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        return m, 0.0, 0.0, False
    t = m / math.sqrt(var / len(d))
    return m, math.sqrt(var), t, abs(t) > T_CRIT


def main():
    regimes = [
        ("short_tail_long_cycle", (50, 200), (3000, 6000)),
        ("balanced_rho", (1500, 3000), (1500, 3000)),
        ("long_tail_short_cycle", (4000, 7000), (50, 200)),
    ]
    # Warmup
    w_nxt = make_rho(100, 100)
    floyd_detect(w_nxt); brent_detect(w_nxt); hashset_detect(w_nxt)

    algos = [("floyd", floyd_detect), ("brent", brent_detect), ("hashset", hashset_detect)]
    results = {"seeds": SEEDS, "t_crit": T_CRIT, "repeats_median": 3, "regimes": {}}
    for label, mu_rng, lam_rng in regimes:
        e_floyd, e_brent, e_hash = [], [], []
        t_floyd, t_brent, t_hash = [], [], []
        mem_hash = []
        for s in SEEDS:
            rng = random.Random(s)
            mu = rng.randint(*mu_rng)
            lam = rng.randint(*lam_rng)
            nxt = make_rho(mu, lam)
            order_rng = random.Random(s * 17 + mu)
            runs = {"floyd": [], "brent": [], "hashset": []}
            outs = {}
            for _ in range(3):
                perm = list(algos)
                order_rng.shuffle(perm)
                for name, fn in perm:
                    t0 = time.perf_counter()
                    res = fn(nxt)
                    t1 = time.perf_counter()
                    runs[name].append((t1 - t0) * 1000.0)
                    outs[name] = res
            assert outs["floyd"][:2] == outs["brent"][:2] == outs["hashset"][:2] == (mu, lam)
            e_floyd.append(outs["floyd"][2]); e_brent.append(outs["brent"][2]); e_hash.append(outs["hashset"][2])
            t_floyd.append(statistics.median(runs["floyd"]))
            t_brent.append(statistics.median(runs["brent"]))
            t_hash.append(statistics.median(runs["hashset"]))
            mem_hash.append(outs["hashset"][3])

        _, _, tv_e, sig_e = paired_t(e_floyd, e_brent)
        _, _, tv_t, sig_t = paired_t(t_floyd, t_brent)
        red_pct = round((1.0 - sum(e_brent) / sum(e_floyd)) * 100.0, 2)
        results["regimes"][label] = {
            "floyd_evals": round(statistics.mean(e_floyd), 1),
            "floyd_evals_std": round(statistics.stdev(e_floyd), 1),
            "brent_evals": round(statistics.mean(e_brent), 1),
            "brent_evals_std": round(statistics.stdev(e_brent), 1),
            "hashset_evals": round(statistics.mean(e_hash), 1),
            "hashset_evals_std": round(statistics.stdev(e_hash), 1),
            "brent_eval_reduction_vs_floyd_pct": red_pct,
            "paired_t_evals": round(tv_e, 3),
            "sig_evals": sig_e,
            "floyd_ms": round(statistics.mean(t_floyd), 3),
            "floyd_ms_std": round(statistics.stdev(t_floyd), 3),
            "brent_ms": round(statistics.mean(t_brent), 3),
            "brent_ms_std": round(statistics.stdev(t_brent), 3),
            "hashset_ms": round(statistics.mean(t_hash), 3),
            "hashset_ms_std": round(statistics.stdev(t_hash), 3),
            "brent_vs_floyd_ms_ratio": round(sum(t_brent) / sum(t_floyd), 3),
            "paired_t_ms": round(tv_t, 3),
            "sig_ms": sig_t,
            "hashset_peak_entries": round(statistics.mean(mem_hash), 1),
        }
    all_red = all(r["brent_eval_reduction_vs_floyd_pct"] >= 20.0 and r["sig_evals"] for r in results["regimes"].values())
    any_red = any(r["brent_eval_reduction_vs_floyd_pct"] >= 20.0 and r["sig_evals"] for r in results["regimes"].values())
    results["verdict"] = "成立" if all_red else ("有条件成立" if any_red else "已否证")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    labels = list(results["regimes"].keys())
    x = range(len(labels)); w = 0.25
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), dpi=130)
    tick_names = ["Short Tail /\nLong Cycle", "Balanced\nRho", "Long Tail /\nShort Cycle"]

    ax1.bar([i-w for i in x], [results["regimes"][k]["floyd_evals"] for k in labels], w,
            yerr=[results["regimes"][k]["floyd_evals_std"] for k in labels], capsize=3,
            label="Floyd (O(1) mem)", color="#ef4444")
    ax1.bar(x, [results["regimes"][k]["brent_evals"] for k in labels], w,
            yerr=[results["regimes"][k]["brent_evals_std"] for k in labels], capsize=3,
            label="Brent (O(1) mem)", color="#2563eb")
    ax1.bar([i+w for i in x], [results["regimes"][k]["hashset_evals"] for k in labels], w,
            yerr=[results["regimes"][k]["hashset_evals_std"] for k in labels], capsize=3,
            label="HashSet (O(mu+lam))", color="#10b981")
    ax1.set_xticks(list(x)); ax1.set_xticklabels(tick_names)
    ax1.set_ylabel("Mean f(x) Evaluations (± std)")
    ax1.set_title("Function Evaluations (12 seeds)")
    ax1.legend(fontsize=8); ax1.grid(axis="y", alpha=0.3)

    ax2.bar([i-w for i in x], [results["regimes"][k]["floyd_ms"] for k in labels], w,
            yerr=[results["regimes"][k]["floyd_ms_std"] for k in labels], capsize=3,
            label="Floyd", color="#ef4444")
    ax2.bar(x, [results["regimes"][k]["brent_ms"] for k in labels], w,
            yerr=[results["regimes"][k]["brent_ms_std"] for k in labels], capsize=3,
            label="Brent", color="#2563eb")
    ax2.bar([i+w for i in x], [results["regimes"][k]["hashset_ms"] for k in labels], w,
            yerr=[results["regimes"][k]["hashset_ms_std"] for k in labels], capsize=3,
            label="HashSet", color="#10b981")
    ax2.set_xticks(list(x)); ax2.set_xticklabels(tick_names)
    ax2.set_ylabel("Wall-Clock Runtime (ms ± std, array f(x))")
    ax2.set_title("Wall-Clock Time on Cheap Array Indexing")
    ax2.legend(fontsize=8); ax2.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close()
    print("P12 DONE:", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
