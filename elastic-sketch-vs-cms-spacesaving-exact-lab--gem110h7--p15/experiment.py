#!/usr/bin/env python3
"""Elastic Sketch vs Count-Min Sketch vs Space-Saving vs Exact Counter (gem110h7--p15)."""
import bisect, json, math, os, random, statistics, time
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
    # ~16 KB budget: 4 rows * 1024 uint32 = 16,384 bytes
    def __init__(self, d=4, w=1024, seed=1):
        rng = random.Random(seed)
        self.d, self.w = d, w
        self.A = [rng.randrange(1, 0x7FFFFFFF) | 1 for _ in range(d)]
        self.B = [rng.randrange(0, 0x7FFFFFFF) for _ in range(d)]
        self.tbl = [[0] * w for _ in range(d)]

    def update(self, k, delta=1):
        for i in range(self.d):
            self.tbl[i][((self.A[i] * k + self.B[i]) & 0xFFFFFFFF) % self.w] += delta

    def query(self, k):
        return min(self.tbl[i][((self.A[i] * k + self.B[i]) & 0xFFFFFFFF) % self.w] for i in range(self.d))

class ElasticSketch:
    """Yang et al. (SIGCOMM 2018) Elastic Sketch (Heavy Part + Ostracism + Light CMS).
    Memory budget (~16 KB):
      Heavy Part: 256 buckets * 24 B = 6,144 B
      Light Part: 4 rows * 640 uint32 = 10,240 B -> total 16,384 B
    """
    def __init__(self, heavy_buckets=256, lam=8, seed=1):
        self.m = heavy_buckets
        self.lam = lam
        rng = random.Random(seed + 77)
        self.ha = rng.randrange(1, 0x7FFFFFFF) | 1
        self.hb = rng.randrange(0, 0x7FFFFFFF)
        # Each bucket: [key, pos_vote, neg_vote, flag]
        self.heavy = [[None, 0, 0, False] for _ in range(heavy_buckets)]
        self.light = CountMinSketch(d=4, w=640, seed=seed + 13)

    def update(self, k):
        idx = ((self.ha * k + self.hb) & 0xFFFFFFFF) % self.m
        b = self.heavy[idx]
        if b[0] is None:
            b[0] = k; b[1] = 1; b[2] = 0; b[3] = False
        elif b[0] == k:
            b[1] += 1
        else:
            b[2] += 1
            if b[2] >= self.lam * b[1]:
                # Evict old key to Light Part and admit new key
                self.light.update(b[0], b[1])
                b[0] = k; b[1] = 1; b[2] = 0; b[3] = True
            else:
                self.light.update(k, 1)

    def query(self, k):
        idx = ((self.ha * k + self.hb) & 0xFFFFFFFF) % self.m
        b = self.heavy[idx]
        if b[0] == k:
            return b[1] + (self.light.query(k) if b[3] else 0)
        return self.light.query(k)

class SpaceSaving:
    """Metwally et al. (2005) Space-Saving heavy-hitter summary (~16 KB: 512 counters * 32 B)."""
    def __init__(self, k=512):
        self.k = k
        self.counts = {}

    def update(self, key):
        if key in self.counts:
            self.counts[key] += 1
        elif len(self.counts) < self.k:
            self.counts[key] = 1
        else:
            min_k = min(self.counts, key=self.counts.get)
            min_v = self.counts.pop(min_k)
            self.counts[key] = min_v + 1

    def query(self, key):
        return self.counts.get(key, 0)

def gen_zipf_stream(seed, n=30000, vocab=5000, alpha=1.15):
    rng = random.Random(seed)
    weights = [1.0 / ((i + 1) ** alpha) for i in range(vocab)]
    tot = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / tot
        cdf.append(acc)
    return [bisect.bisect_left(cdf, rng.random()) + 1 for _ in range(n)]

def run():
    N = 30000
    algos = ["elastic_sketch", "count_min_sketch", "space_saving", "exact_counter"]
    raw = {a: {"top50_are": [], "all_aae": [], "update_ms": []} for a in algos}

    for seed in SEEDS:
        stream = gen_zipf_stream(seed, n=N, vocab=5000, alpha=1.15)
        t0 = time.perf_counter()
        exact = Counter(stream)
        raw["exact_counter"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["exact_counter"]["top50_are"].append(0.0)
        raw["exact_counter"]["all_aae"].append(0.0)

        top50 = [k for k, _ in exact.most_common(50)]
        all_keys = list(exact.keys())

        # Elastic Sketch (~16 KB)
        es = ElasticSketch(heavy_buckets=256, lam=8, seed=seed)
        t0 = time.perf_counter()
        for k in stream:
            es.update(k)
        raw["elastic_sketch"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["elastic_sketch"]["top50_are"].append(sum(abs(es.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["elastic_sketch"]["all_aae"].append(sum(abs(es.query(k) - exact[k]) for k in all_keys) / len(all_keys))

        # CMS (~16 KB)
        cms = CountMinSketch(d=4, w=1024, seed=seed)
        t0 = time.perf_counter()
        for k in stream:
            cms.update(k)
        raw["count_min_sketch"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["count_min_sketch"]["top50_are"].append(sum(abs(cms.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["count_min_sketch"]["all_aae"].append(sum(abs(cms.query(k) - exact[k]) for k in all_keys) / len(all_keys))

        # Space-Saving (~16 KB)
        ss = SpaceSaving(k=512)
        t0 = time.perf_counter()
        for k in stream:
            ss.update(k)
        raw["space_saving"]["update_ms"].append((time.perf_counter() - t0) * 1000.0)
        raw["space_saving"]["top50_are"].append(sum(abs(ss.query(k) - exact[k]) / exact[k] for k in top50) / len(top50))
        raw["space_saving"]["all_aae"].append(sum(abs(ss.query(k) - exact[k]) for k in all_keys) / len(all_keys))

    summary = {
        a: {m: {"mean": statistics.mean(raw[a][m]), "sd": statistics.stdev(raw[a][m])} for m in ("top50_are", "all_aae", "update_ms")}
        for a in algos
    }
    tests = {
        "top50_are_elastic_vs_cms": paired_t_df11(raw["elastic_sketch"]["top50_are"], raw["count_min_sketch"]["top50_are"]),
        "top50_are_elastic_vs_ss": paired_t_df11(raw["elastic_sketch"]["top50_are"], raw["space_saving"]["top50_are"]),
        "all_aae_elastic_vs_cms": paired_t_df11(raw["elastic_sketch"]["all_aae"], raw["count_min_sketch"]["all_aae"]),
        "all_aae_elastic_vs_ss": paired_t_df11(raw["elastic_sketch"]["all_aae"], raw["space_saving"]["all_aae"]),
    }

    beats_cms_hh = tests["top50_are_elastic_vs_cms"]["significant"] and tests["top50_are_elastic_vs_cms"]["mean_diff"] < 0
    beats_cms_all = tests["all_aae_elastic_vs_cms"]["significant"] and tests["all_aae_elastic_vs_cms"]["mean_diff"] < 0
    beats_ss_all = tests["all_aae_elastic_vs_ss"]["significant"] and tests["all_aae_elastic_vs_ss"]["mean_diff"] < 0

    if beats_cms_hh and beats_cms_all and beats_ss_all:
        verdict = "成立"
    elif beats_cms_hh and (beats_cms_all or beats_ss_all):
        verdict = "有条件成立"
    elif beats_cms_hh or beats_cms_all:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project_id": "elastic-sketch-vs-cms-spacesaving-exact-lab--gem110h7--p15",
        "seeds": SEEDS,
        "stream_length": N,
        "memory_budget_bytes": 16384,
        "zipf_alpha": 1.15,
        "hypothesis": "Under an equal 16 KB memory budget on Zipf(1.15) streams (N=30k, 12 seeds), Elastic Sketch achieves significantly lower Top-50 Heavy-Hitter ARE than Count-Min Sketch and lower All-Flow AAE than both CMS and Space-Saving.",
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests_df11": tests,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Elastic\nSketch", "Count-Min\nSketch", "Space-\nSaving", "Exact\nCounter"]
    colors = ["#2563eb", "#0891b2", "#d97706", "#059669"]

    m1 = [summary[a]["top50_are"]["mean"] * 100.0 for a in algos]
    s1 = [summary[a]["top50_are"]["sd"] * 100.0 for a in algos]
    b1 = axes[0].bar(labels, m1, yerr=s1, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(max(m + s for m, s in zip(m1, s1)) * 1.30, 1.0)
    axes[0].set_ylim(0, ymax1)
    axes[0].set_ylabel("Top-50 Heavy-Hitter ARE (%, lower is better)")
    axes[0].set_title("16 KB Budget: Top-50 Heavy-Hitter ARE (12 seeds)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b1, m1, s1):
        axes[0].text(b.get_x() + b.get_width()/2, m + s + ymax1*0.025, f"{m:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    m2 = [summary[a]["all_aae"]["mean"] for a in algos]
    s2 = [summary[a]["all_aae"]["sd"] for a in algos]
    b2 = axes[1].bar(labels, m2, yerr=s2, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax2 = max(max(m + s for m, s in zip(m2, s2)) * 1.30, 1.0)
    axes[1].set_ylim(0, ymax2)
    axes[1].set_ylabel("All-Flow Average Absolute Error (lower is better)")
    axes[1].set_title("16 KB Budget: All-Flow AAE (12 seeds)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b2, m2, s2):
        axes[1].text(b.get_x() + b.get_width()/2, m + s + ymax2*0.025, f"{m:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P15 Elastic Sketch Benchmark (12 seeds, df=11) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict} | top50_are: es={summary['elastic_sketch']['top50_are']['mean']*100:.2f}%, cms={summary['count_min_sketch']['top50_are']['mean']*100:.2f}%, ss={summary['space_saving']['top50_are']['mean']*100:.2f}% | all_aae: es={summary['elastic_sketch']['all_aae']['mean']:.2f}, cms={summary['count_min_sketch']['all_aae']['mean']:.2f}, ss={summary['space_saving']['all_aae']['mean']:.2f}")

if __name__ == "__main__":
    run()
