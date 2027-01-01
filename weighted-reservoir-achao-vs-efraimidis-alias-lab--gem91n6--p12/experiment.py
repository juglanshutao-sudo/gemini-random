#!/usr/bin/env python3
"""12-seed Exploratory Lab: Weighted Reservoir Sampling Efraimidis-Spirakis A-ExpJ vs A-Res, A-Chao & Two-Pass."""
import heapq, json, math, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [9121 + i for i in range(12)]
T_CRIT = 2.201

def a_expj(weights, k, rng):
    # Efraimidis & Spirakis (2006) Algorithm A-ExpJ: O(k log(N/k)) RNG calls
    heap = []
    rng_calls = 0
    for i in range(k):
        u = max(1e-15, rng.random()); rng_calls += 1
        key = u ** (1.0 / weights[i])
        heapq.heappush(heap, (key, i))
    u = max(1e-15, rng.random()); rng_calls += 1
    xw = math.log(u) / math.log(heap[0][0])
    for i in range(k, len(weights)):
        w = weights[i]
        xw -= w
        if xw <= 0.0:
            t = heap[0][0] ** w
            u2 = rng.uniform(t, 1.0); rng_calls += 1
            key = max(1e-15, u2) ** (1.0 / w)
            heapq.heapreplace(heap, (key, i))
            u3 = max(1e-15, rng.random()); rng_calls += 1
            xw = math.log(u3) / math.log(heap[0][0])
    return [idx for _, idx in heap], rng_calls

def a_res(weights, k, rng):
    # Efraimidis & Spirakis (2006) Algorithm A-Res: O(N) RNG calls + min-heap
    heap = []
    rng_calls = 0
    for i, w in enumerate(weights):
        u = max(1e-15, rng.random()); rng_calls += 1
        key = u ** (1.0 / w)
        if len(heap) < k:
            heapq.heappush(heap, (key, i))
        elif key > heap[0][0]:
            heapq.heapreplace(heap, (key, i))
    return [idx for _, idx in heap], rng_calls

def a_chao(weights, k, rng):
    # Chao (1982) sequential weighted reservoir (with-replacement style probability update)
    res = list(range(k))
    w_sum = sum(weights[:k])
    rng_calls = 0
    for i in range(k, len(weights)):
        w_sum += weights[i]
        p = min(1.0, (weights[i] * k) / w_sum)
        rng_calls += 1
        if rng.random() < p:
            res[rng.randrange(k)] = i
            rng_calls += 1
    return res, rng_calls

def two_pass_exact(weights, k, rng):
    # Two-pass exact WOR via full prefix-sum + repeated binary search (requires storing stream)
    total = sum(weights)
    chosen = set()
    rng_calls = 0
    # Build prefix sums
    pref = []
    acc = 0.0
    for w in weights:
        acc += w
        pref.append(acc)
    import bisect
    while len(chosen) < k:
        r = rng.random() * total; rng_calls += 1
        idx = bisect.bisect_left(pref, r)
        if idx >= len(weights):
            idx = len(weights) - 1
        chosen.add(idx)
    return list(chosen), rng_calls

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    deterministic = var <= 1e-18
    t_stat = 0.0 if deterministic and abs(m) <= 1e-18 else ((-1e9 if m < 0 else 1e9) if deterministic else m / math.sqrt(var / len(d)))
    return {"mean_diff": round(m, 4), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT}

def main():
    N, K = 30000, 64
    algos = {"A-ExpJ": a_expj, "A-Res": a_res, "A-Chao": a_chao, "Two-Pass": two_pass_exact}
    times_ms = {a: [] for a in algos}
    rngs = {a: [] for a in algos}
    top_hit = {a: [] for a in algos}

    for s in SEEDS:
        r_gen = random.Random(s)
        # Heavy-tailed Pareto-like weights
        weights = [1.0 + (r_gen.paretovariate(1.8) - 1.0) for _ in range(N)]
        top100 = set(sorted(range(N), key=lambda i: weights[i], reverse=True)[:100])
        for name, fn in algos.items():
            rng = random.Random(s * 17 + 3)
            t0 = time.perf_counter()
            sample, calls = fn(weights, K, rng)
            dt = (time.perf_counter() - t0) * 1000.0
            assert len(sample) == K and len(set(sample)) == K, f"{name} invalid sample!"
            times_ms[name].append(dt)
            rngs[name].append(calls)
            top_hit[name].append(len(set(sample) & top100) / K)

    summary = {}
    for a in algos:
        tm = times_ms[a]
        m_t = sum(tm) / len(tm)
        sd_t = math.sqrt(sum((x - m_t) ** 2 for x in tm) / (len(tm) - 1))
        summary[a] = {
            "mean_ms": round(m_t, 3),
            "std_ms": round(sd_t, 3),
            "mean_rng_calls": round(sum(rngs[a]) / len(rngs[a]), 1),
            "mean_top100_share": round(sum(top_hit[a]) / len(top_hit[a]), 4),
        }

    tests = {
        "expj_vs_ares_ms": paired_t(times_ms["A-ExpJ"], times_ms["A-Res"]),
        "expj_vs_achao_ms": paired_t(times_ms["A-ExpJ"], times_ms["A-Chao"]),
        "expj_vs_twopass_ms": paired_t(times_ms["A-ExpJ"], times_ms["Two-Pass"]),
        "expj_vs_ares_rng": paired_t(rngs["A-ExpJ"], rngs["A-Res"]),
    }

    beats_ares = tests["expj_vs_ares_ms"]["mean_diff"] < 0 and tests["expj_vs_ares_ms"]["significant"]
    beats_achao = tests["expj_vs_achao_ms"]["mean_diff"] < 0 and tests["expj_vs_achao_ms"]["significant"]
    beats_twopass = tests["expj_vs_twopass_ms"]["mean_diff"] < 0 and tests["expj_vs_twopass_ms"]["significant"]
    if beats_ares and beats_achao and beats_twopass:
        verdict = "成立"
    elif beats_ares and beats_achao:
        verdict = "有条件成立"
    elif beats_ares:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {"seeds": len(SEEDS), "N": N, "k": K, "verdict": verdict, "summary": summary, "paired_t_tests": tests}
    Path(__file__).with_name("results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = list(algos.keys())
    ms_vals = [summary[a]["mean_ms"] for a in names]
    ms_err = [summary[a]["std_ms"] for a in names]
    rng_vals = [summary[a]["mean_rng_calls"] for a in names]
    cols = ["#16a34a", "#2563eb", "#f59e0b", "#64748b"]
    ax1.bar(names, ms_vals, yerr=ms_err, capsize=4, color=cols, width=0.52)
    for i, v in enumerate(ms_vals):
        ax1.text(i, v + ms_err[i] + 0.3, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    ax1.set_ylabel("Wall-Clock Runtime (ms, lower is better)")
    ax1.set_title(f"Stream Runtime (N={N}, k={K}, 12 Seeds)")
    ax1.set_ylim(0, max(v + e for v, e in zip(ms_vals, ms_err)) * 1.22)
    ax1.grid(axis="y", alpha=0.3)

    ax2.bar(names, rng_vals, color=cols, width=0.52)
    ax2.set_yscale("log")
    for i, v in enumerate(rng_vals):
        ax2.text(i, v * 1.18, f"{int(round(v))}", ha="center", va="bottom", fontsize=8.5)
    ax2.set_ylabel("RNG Calls per Stream (log scale)")
    ax2.set_title("Random Number Generator Calls")
    ax2.set_ylim(10, max(rng_vals) * 3.0)
    ax2.grid(axis="y", alpha=0.3)

    fig.suptitle("P12 Weighted Reservoir Sampling: A-ExpJ vs A-Res, A-Chao & Two-Pass", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print("P12 DONE:", verdict, json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
