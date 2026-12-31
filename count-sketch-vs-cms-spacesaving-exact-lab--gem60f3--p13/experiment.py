#!/usr/bin/env python3
"""
Count-Sketch (Charikar et al. 2002) vs Count-Min Sketch vs Space-Saving vs Exact Counter.
12-seed reproducible benchmark across 3 regimes:
1. Signed Turnstile Stream (insertions + deletions, net frequencies can be small/negative)
2. Positive Zipf Heavy-Tail (alpha=1.2, positive updates only)
3. Positive Flat Zipf (alpha=0.6, high collision noise)
All sketches constrained to equal 256-slot logical budget (d=4 rows x w=64 cols; Space-Saving k=128 key-count pairs;
note Python dict/key overhead differs from raw C int arrays, and Space-Saving is insert-only by design).
"""
import bisect
import json
import math
import random
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [101 + 101 * i for i in range(12)]
T_CRIT_DF11 = 2.201


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11}


def make_hash_params(d, seed):
    rng = random.Random(seed)
    P = 2147483647
    return [
        (rng.randint(1, P - 1), rng.randint(0, P - 1),
         rng.randint(1, P - 1), rng.randint(0, P - 1), P)
        for _ in range(d)
    ]


class CountSketch:
    def __init__(self, d=4, w=64, seed=1):
        self.d, self.w = d, w
        self.table = [[0] * w for _ in range(d)]
        self.params = make_hash_params(d, seed)

    def _idx_sign(self, r, key):
        a, b, sa, sb, P = self.params[r]
        idx = ((a * key + b) % P) % self.w
        sgn = 1 if (((sa * key + sb) % P) & 1) == 0 else -1
        return idx, sgn

    def update(self, key, delta):
        for r in range(self.d):
            idx, sgn = self._idx_sign(r, key)
            self.table[r][idx] += sgn * delta

    def query(self, key):
        vals = []
        for r in range(self.d):
            idx, sgn = self._idx_sign(r, key)
            vals.append(sgn * self.table[r][idx])
        vals.sort()
        mid = len(vals) // 2
        return 0.5 * (vals[mid - 1] + vals[mid]) if len(vals) % 2 == 0 else float(vals[mid])


class CountMinSketch:
    def __init__(self, d=4, w=64, seed=1):
        self.d, self.w = d, w
        self.table = [[0] * w for _ in range(d)]
        self.params = make_hash_params(d, seed)

    def update(self, key, delta):
        for r in range(self.d):
            a, b, _, _, P = self.params[r]
            idx = ((a * key + b) % P) % self.w
            self.table[r][idx] += delta

    def query(self, key):
        vals = []
        for r in range(self.d):
            a, b, _, _, P = self.params[r]
            idx = ((a * key + b) % P) % self.w
            vals.append(self.table[r][idx])
        return float(min(vals))


class SpaceSaving:
    def __init__(self, k=128):
        self.k = k
        self.counts = {}

    def update(self, key, delta):
        if delta < 0:
            if key in self.counts:
                self.counts[key] += delta
            return
        if key in self.counts:
            self.counts[key] += delta
        elif len(self.counts) < self.k:
            self.counts[key] = delta
        else:
            min_key = min(self.counts, key=self.counts.get)
            min_val = self.counts.pop(min_key)
            self.counts[key] = min_val + delta

    def query(self, key):
        return float(self.counts.get(key, 0))


def gen_zipf_stream(n_events, domain, alpha, rng, signed=False):
    weights = [1.0 / ((i + 1) ** alpha) for i in range(domain)]
    total = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / total
        cdf.append(acc)
    events = []
    for _ in range(n_events):
        u = rng.random()
        key = bisect.bisect_left(cdf, u) + 1
        delta = (1 if rng.random() < 0.55 else -1) if signed else 1
        events.append((key, delta))
    return events


def main():
    DOMAIN = 800
    N_EVENTS = 6000
    regimes = [
        {"name": "Signed Turnstile (a=1.0)", "alpha": 1.0, "signed": True},
        {"name": "Zipf Heavy-Tail (a=1.2)", "alpha": 1.2, "signed": False},
        {"name": "Zipf Flat (a=0.6)", "alpha": 0.6, "signed": False},
    ]
    methods = ["Count-Sketch", "Count-Min Sketch", "Space-Saving (k=128)", "Exact Counter"]
    results = {"domain": DOMAIN, "n_events": N_EVENTS, "seeds": SEEDS, "t_crit_df11": T_CRIT_DF11, "regimes": {}}

    for reg in regimes:
        mae_map = {m: [] for m in methods}
        bias_map = {m: [] for m in methods}
        for seed in SEEDS:
            rng = random.Random(seed)
            events = gen_zipf_stream(N_EVENTS, DOMAIN, reg["alpha"], rng, signed=reg["signed"])
            exact = defaultdict(int)
            cs = CountSketch(d=4, w=64, seed=seed * 13 + 3)
            cms = CountMinSketch(d=4, w=64, seed=seed * 13 + 5)
            ss = SpaceSaving(k=128)
            for key, delta in events:
                exact[key] += delta
                cs.update(key, delta)
                cms.update(key, delta)
                ss.update(key, delta)

            top_keys = sorted(exact.keys(), key=lambda k: abs(exact[k]), reverse=True)[:50]
            for name, obj in [
                ("Count-Sketch", cs),
                ("Count-Min Sketch", cms),
                ("Space-Saving (k=128)", ss),
                ("Exact Counter", None),
            ]:
                if obj is None:
                    mae_map[name].append(0.0)
                    bias_map[name].append(0.0)
                else:
                    errs = [obj.query(k) - exact[k] for k in top_keys]
                    mae_map[name].append(sum(abs(e) for e in errs) / len(errs))
                    bias_map[name].append(sum(errs) / len(errs))

        summary = {}
        for m in methods:
            ms = mae_map[m]
            bs = bias_map[m]
            mm = sum(ms) / len(ms)
            sm = math.sqrt(sum((x - mm) ** 2 for x in ms) / (len(ms) - 1))
            mb = sum(bs) / len(bs)
            summary[m] = {
                "mean_mae": round(mm, 3),
                "std_mae": round(sm, 3),
                "mean_signed_bias": round(mb, 3),
            }

        tests = {
            "CS_vs_CMS_mae": paired_t_df11(mae_map["Count-Sketch"], mae_map["Count-Min Sketch"]),
            "CS_vs_SS_mae": paired_t_df11(mae_map["Count-Sketch"], mae_map["Space-Saving (k=128)"]),
            "CMS_vs_SS_mae": paired_t_df11(mae_map["Count-Min Sketch"], mae_map["Space-Saving (k=128)"]),
        }
        results["regimes"][reg["name"]] = {"summary": summary, "paired_tests": tests}

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6), dpi=150)
    reg_names = [r["name"] for r in regimes]
    x = np.arange(len(reg_names))
    w = 0.24
    plot_methods = ["Count-Sketch", "Count-Min Sketch", "Space-Saving (k=128)"]
    colors = ["#1b9e77", "#d95f02", "#7570b3"]

    ax = axes[0]
    for idx, m in enumerate(plot_methods):
        means = [results["regimes"][rn]["summary"][m]["mean_mae"] for rn in reg_names]
        stds = [results["regimes"][rn]["summary"][m]["std_mae"] for rn in reg_names]
        bars = ax.bar(x + (idx - 1) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[idx], alpha=0.9)
        for bar, v, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, v + sd + 1.5, f"{v:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_names, fontsize=8.5)
    ax.set_ylabel("Top-50 Frequency MAE (lower is better)")
    ax.set_title("Estimation MAE Under Equal 256-Slot Budget")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    ax2 = axes[1]
    for idx, m in enumerate(plot_methods):
        biases = [results["regimes"][rn]["summary"][m]["mean_signed_bias"] for rn in reg_names]
        bars = ax2.bar(x + (idx - 1) * w, biases, w, label=m, color=colors[idx], alpha=0.9)
        for bar, v in zip(bars, biases):
            va = "bottom" if v >= 0 else "top"
            off = 1.2 if v >= 0 else -1.2
            ax2.text(bar.get_x() + bar.get_width() / 2, v + off, f"{v:+.1f}", ha="center", va=va, fontsize=7.5)
    ax2.axhline(0, color="#333", linewidth=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(reg_names, fontsize=8.5)
    ax2.set_ylabel("Mean Signed Bias (est - true)")
    ax2.set_title("Estimator Bias: Unbiased CS vs One-Sided CMS/SS")
    ymin, ymax = ax2.get_ylim()
    ax2.set_ylim(ymin * 1.25 - 4, ymax * 1.25 + 4)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(fontsize=8, loc="upper right")

    fig.suptitle("Count-Sketch vs Count-Min Sketch vs Space-Saving (12 Seeds, 256-Slot Budget)", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P13 DONE")
    for rn, data in results["regimes"].items():
        print(rn, {k: (v["mean_mae"], v["mean_signed_bias"]) for k, v in data["summary"].items()}, data["paired_tests"])


if __name__ == "__main__":
    main()
