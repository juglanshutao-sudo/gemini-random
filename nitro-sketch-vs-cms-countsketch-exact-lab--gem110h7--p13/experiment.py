#!/usr/bin/env python3
"""NitroSketch vs Count-Min Sketch vs CountSketch vs Exact Counter (gem110h7--p13)."""
import json, math, os, random, statistics, time
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d),
                "significant": abs(mean_d) > 1e-18, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "sd_diff": math.sqrt(var_d), "t_stat": t_stat,
            "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

class CountMinSketch:
    def __init__(self, d=5, w=1024, seed=1):
        rng = random.Random(seed)
        self.d, self.w = d, w
        self.A = [rng.randrange(1, 0x7FFFFFFF) | 1 for _ in range(d)]
        self.B = [rng.randrange(0, 0x7FFFFFFF) for _ in range(d)]
        self.tbl = [[0] * w for _ in range(d)]

    def update_stream(self, stream):
        d, w, A, B, tbl = self.d, self.w, self.A, self.B, self.tbl
        for k in stream:
            for i in range(d):
                tbl[i][((A[i] * k + B[i]) & 0xFFFFFFFF) % w] += 1

    def query(self, k):
        return min(self.tbl[i][((self.A[i] * k + self.B[i]) & 0xFFFFFFFF) % self.w] for i in range(self.d))

class CountSketch:
    def __init__(self, d=5, w=1024, seed=1):
        rng = random.Random(seed)
        self.d, self.w = d, w
        self.A = [rng.randrange(1, 0x7FFFFFFF) | 1 for _ in range(d)]
        self.B = [rng.randrange(0, 0x7FFFFFFF) for _ in range(d)]
        self.S = [rng.randrange(1, 0x7FFFFFFF) | 1 for _ in range(d)]
        self.tbl = [[0.0] * w for _ in range(d)]

    def update_stream(self, stream):
        d, w, A, B, S, tbl = self.d, self.w, self.A, self.B, self.S, self.tbl
        for k in stream:
            for i in range(d):
                idx = ((A[i] * k + B[i]) & 0xFFFFFFFF) % w
                sgn = 1.0 if (((S[i] * k + B[i]) >> 16) & 1) == 0 else -1.0
                tbl[i][idx] += sgn

    def query(self, k):
        vals = []
        for i in range(self.d):
            idx = ((self.A[i] * k + self.B[i]) & 0xFFFFFFFF) % self.w
            sgn = 1.0 if (((self.S[i] * k + self.B[i]) >> 16) & 1) == 0 else -1.0
            vals.append(self.tbl[i][idx] * sgn)
        vals.sort()
        return max(0.0, vals[self.d // 2])

class NitroSketch(CountSketch):
    """Liu et al. (SIGCOMM 2019) geometric-skipping subsampled CountSketch."""
    def __init__(self, d=5, w=1024, p=0.25, seed=1):
        super().__init__(d=d, w=w, seed=seed)
        self.p = p
        self.inv_p = 1.0 / p
        self.log1mp = math.log(1.0 - p)
        self.rng = random.Random(seed + 999)

    def _geom(self):
        u = self.rng.random()
        if u <= 1e-12:
            u = 1e-12
        return int(math.log(u) / self.log1mp)

    def update_stream(self, stream):
        d, w = self.d, self.w
        A, B, S, tbl = self.A, self.B, self.S, self.tbl
        inv_p = self.inv_p
        skip = self._geom()
        for k in stream:
            if skip >= d:
                skip -= d
                continue
            r = skip
            while r < d:
                idx = ((A[r] * k + B[r]) & 0xFFFFFFFF) % w
                sgn = inv_p if (((S[r] * k + B[r]) >> 16) & 1) == 0 else -inv_p
                tbl[r][idx] += sgn
                r += 1 + self._geom()
            skip = r - d

def gen_zipf_stream(seed, n=40000, vocab=4000, alpha=1.2):
    rng = random.Random(seed)
    weights = [1.0 / ((i + 1) ** alpha) for i in range(vocab)]
    tot = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / tot
        cdf.append(acc)
    import bisect
    return [bisect.bisect_left(cdf, rng.random()) + 1 for _ in range(n)]

def run():
    N = 40000
    algos = ["nitro_sketch", "count_sketch", "count_min_sketch", "exact_counter"]
    raw = {a: {"update_ms": [], "top50_mre": [], "l1_rel_err": []} for a in algos}

    for seed in SEEDS:
        stream = gen_zipf_stream(seed, n=N, vocab=4000, alpha=1.2)
        t0 = time.perf_counter()
        exact = Counter(stream)
        t_exact = (time.perf_counter() - t0) * 1000.0
        raw["exact_counter"]["update_ms"].append(t_exact)
        raw["exact_counter"]["top50_mre"].append(0.0)
        raw["exact_counter"]["l1_rel_err"].append(0.0)
        top50 = [k for k, _ in exact.most_common(50)]
        all_keys = list(exact.keys())

        # Count-Min Sketch (symmetric batch update_stream)
        cms = CountMinSketch(d=5, w=1024, seed=seed)
        t0 = time.perf_counter()
        cms.update_stream(stream)
        raw["count_min_sketch"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["count_min_sketch"]["top50_mre"].append(sum(abs(cms.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["count_min_sketch"]["l1_rel_err"].append(sum(abs(cms.query(k) - exact[k]) for k in all_keys) / N)

        # CountSketch (symmetric batch update_stream)
        cs = CountSketch(d=5, w=1024, seed=seed)
        t0 = time.perf_counter()
        cs.update_stream(stream)
        raw["count_sketch"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["count_sketch"]["top50_mre"].append(sum(abs(cs.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["count_sketch"]["l1_rel_err"].append(sum(abs(cs.query(k) - exact[k]) for k in all_keys) / N)

        # NitroSketch (p=0.25)
        ns = NitroSketch(d=5, w=1024, p=0.25, seed=seed)
        t0 = time.perf_counter()
        ns.update_stream(stream)
        raw["nitro_sketch"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["nitro_sketch"]["top50_mre"].append(sum(abs(ns.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["nitro_sketch"]["l1_rel_err"].append(sum(abs(ns.query(k) - exact[k]) for k in all_keys) / N)

    summary = {
        a: {m: {"mean": statistics.mean(raw[a][m]), "sd": statistics.stdev(raw[a][m])} for m in ("update_ms", "top50_mre", "l1_rel_err")}
        for a in algos
    }
    tests = {
        "update_ms_nitro_vs_cs": paired_t_df11(raw["nitro_sketch"]["update_ms"], raw["count_sketch"]["update_ms"]),
        "update_ms_nitro_vs_cms": paired_t_df11(raw["nitro_sketch"]["update_ms"], raw["count_min_sketch"]["update_ms"]),
        "top50_mre_nitro_vs_cs": paired_t_df11(raw["nitro_sketch"]["top50_mre"], raw["count_sketch"]["top50_mre"]),
        "l1_err_nitro_vs_cs": paired_t_df11(raw["nitro_sketch"]["l1_rel_err"], raw["count_sketch"]["l1_rel_err"]),
    }

    speedup_cs = summary["count_sketch"]["update_ms"]["mean"] / summary["nitro_sketch"]["update_ms"]["mean"]
    faster = tests["update_ms_nitro_vs_cs"]["significant"] and speedup_cs >= 2.0
    hh_ok = summary["nitro_sketch"]["top50_mre"]["mean"] < 0.10
    worse_tail = tests["l1_err_nitro_vs_cs"]["significant"] and tests["l1_err_nitro_vs_cs"]["mean_diff"] > 0

    if faster and hh_ok and worse_tail:
        verdict = "有条件成立"
    elif faster and hh_ok and not worse_tail:
        verdict = "成立"
    elif faster or hh_ok:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project_id": "nitro-sketch-vs-cms-countsketch-exact-lab--gem110h7--p13",
        "seeds": SEEDS,
        "stream_length": N,
        "zipf_alpha": 1.2,
        "nitro_p": 0.25,
        "speedup_vs_countsketch": speedup_cs,
        "hypothesis": "On Zipf(alpha=1.2) streams (N=40k, 12 seeds), NitroSketch (p=0.25) achieves >=2.0x faster update time than full CountSketch while keeping Top-50 Heavy-Hitter MRE < 10%, trading off higher L1 tail error.",
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests_df11": tests,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["NitroSketch\n(p=0.25)", "CountSketch\n(Full)", "Count-Min\n(Full)", "Exact\nCounter"]
    colors = ["#2563eb", "#7c3aed", "#0891b2", "#059669"]

    m1 = [summary[a]["update_ms"]["mean"] for a in algos]
    s1 = [summary[a]["update_ms"]["sd"] for a in algos]
    b1 = axes[0].bar(labels, m1, yerr=s1, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(m + s for m, s in zip(m1, s1)) * 1.28
    axes[0].set_ylim(0, ymax1)
    axes[0].set_ylabel("Stream Update Time (ms, lower is better)")
    axes[0].set_title(f"40k Zipf(1.2) Update Time ({speedup_cs:.2f}x vs CountSketch)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b1, m1, s1):
        axes[0].text(b.get_x() + b.get_width()/2, m + s + ymax1*0.025, f"{m:.1f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    m2 = [summary[a]["top50_mre"]["mean"] * 100.0 for a in algos]
    s2 = [summary[a]["top50_mre"]["sd"] * 100.0 for a in algos]
    b2 = axes[1].bar(labels, m2, yerr=s2, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax2 = max(max(m + s for m, s in zip(m2, s2)) * 1.32, 1.0)
    axes[1].set_ylim(0, ymax2)
    axes[1].set_ylabel("Top-50 Heavy-Hitter MRE (%, lower is better)")
    axes[1].set_title("Top-50 Heavy-Hitter Estimation Error (12 seeds)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b2, m2, s2):
        axes[1].text(b.get_x() + b.get_width()/2, m + s + ymax2*0.025, f"{m:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P13 NitroSketch Benchmark (12 seeds, df=11) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict} | speedup_vs_cs={speedup_cs:.2f}x | nitro_ms={summary['nitro_sketch']['update_ms']['mean']:.2f} vs cs_ms={summary['count_sketch']['update_ms']['mean']:.2f} | top50_mre: nitro={summary['nitro_sketch']['top50_mre']['mean']*100:.2f}%, cs={summary['count_sketch']['top50_mre']['mean']*100:.2f}%")

if __name__ == "__main__":
    run()
