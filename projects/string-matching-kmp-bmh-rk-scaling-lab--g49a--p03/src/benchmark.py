"""Benchmark 4 exact string matching algorithms across DNA, ASCII-64, and Periodic Adversarial."""
import csv
import json
import os
import random
import statistics
import string
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matching_algos import naive_search, kmp_search, bmh_search, rabin_karp_search

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASCII64 = string.ascii_letters + string.digits + "_-"


def gen_case(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    m = 24
    if regime == "dna":
        alpha = "ACGT"
        text = "".join(rng.choice(alpha) for _ in range(n))
        pat = "".join(rng.choice(alpha) for _ in range(m))
        return text, pat
    if regime == "ascii64":
        text = "".join(rng.choice(ASCII64) for _ in range(n))
        pat = "".join(rng.choice(ASCII64) for _ in range(m))
        return text, pat
    # Periodic adversarial: mostly 'a' with rare 'b'
    text = "a" * (n - 1) + "b"
    pat = "a" * (m - 1) + "b"
    return text, pat


def measure(fn, text, pat, repeats=2):
    fn(text, pat)
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(text, pat)
        best = min(best, (time.perf_counter() - t0) * 1000.0)
    return best


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    regimes = [
        ("dna", "DNA Alphabet (|Sigma|=4, m=24)"),
        ("ascii64", "ASCII-64 Code/Text (|Sigma|=64, m=24)"),
        ("periodic_adv", "Periodic Adversarial (a^(n-1)b, m=24)"),
    ]
    sizes = [2000, 5000, 10000, 20000, 40000]
    algos = [
        ("Naive Brute-Force", naive_search, "#d62728", "s"),
        ("KMP (O(n+m))", kmp_search, "#1f77b4", "o"),
        ("Boyer-Moore-Horspool", bmh_search, "#2ca02c", "D"),
        ("Rabin-Karp Rolling Hash", rabin_karp_search, "#ff7f0e", "^"),
    ]
    rows = []
    for rkey, _ in regimes:
        for n in sizes:
            instances = [gen_case(n, rkey, 4903 + k * 53 + n) for k in range(5)]
            ref = kmp_search(*instances[0])
            for aname, afn, _, _ in algos:
                assert afn(*instances[0]) == ref, f"Mismatch {aname}"
                ts = [measure(afn, t, p) for t, p in instances]
                qs = statistics.quantiles(ts, n=4, method="inclusive")
                rows.append({
                    "regime": rkey,
                    "n": n,
                    "algorithm": aname,
                    "p25_ms": round(qs[0], 4),
                    "median_ms": round(qs[1], 4),
                    "p75_ms": round(qs[2], 4),
                })

    with open(os.path.join(ROOT, "data", "benchmark_results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "data", "benchmark_summary.json"), "w") as f:
        json.dump(rows, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, (rkey, rtitle) in zip(axes, regimes):
        for aname, _, color, marker in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == aname]
            xs = [r["n"] for r in sub]
            ys = [r["median_ms"] for r in sub]
            yerr_lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in sub]
            yerr_hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in sub]
            ax.errorbar(xs, ys, yerr=[yerr_lo, yerr_hi], label=aname, color=color,
                        marker=marker, linewidth=2, capsize=3)
        ax.set_title(rtitle, fontweight="bold")
        ax.set_xlabel("Text Length n")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.grid(True, which="both", linestyle="--", alpha=0.3)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), frameon=True)
    fig.suptitle("Exact String Matching Scaling: 5-Instance Median & True IQR", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(os.path.join(ROOT, "assets", "benchmark.png"), dpi=160)
    print(f"P03 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
