"""Benchmark 4 exact string matching algorithms (V2: true BMH-adversarial b+a^(m-1), log x-axis, 5 repeats)."""
import csv, json, os, random, statistics, string, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter
from matching_algos import naive_search, kmp_search, bmh_search, rabin_karp_search

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASCII64 = string.ascii_letters + string.digits + "_-"


def gen_case(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    m = 24
    if regime == "dna":
        alpha = "ACGT"
        return "".join(rng.choice(alpha) for _ in range(n)), "".join(rng.choice(alpha) for _ in range(m))
    if regime == "ascii64":
        return "".join(rng.choice(ASCII64) for _ in range(n)), "".join(rng.choice(ASCII64) for _ in range(m))
    # True BMH + Naive worst-case: text = c^n with rare sentinel at seed-varied position, pat = d + c^(m-1)
    ch = rng.choice("abcde")
    sent = "z"
    pos = rng.randint(n // 2, n - m)
    text = ch * pos + sent + ch * (n - pos - 1)
    pat = sent + ch * (m - 1)
    return text, pat


def measure(fn, text, pat, repeats=5):
    res = fn(text, pat)
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(text, pat)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts), res


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    regimes = [
        ("dna", "DNA Alphabet (|Sigma|=4, m=24)"),
        ("ascii64", "ASCII-64 Code/Text (|Sigma|=64, m=24)"),
        ("bmh_adv", "Periodic BMH-Worst (pat = z + c^23)"),
    ]
    sizes = [2000, 5000, 10000, 20000, 40000]
    algos = [
        ("Naive Brute-Force", naive_search, "#d62728", "s", "-."),
        ("KMP (O(n+m))", kmp_search, "#1f77b4", "o", "-"),
        ("Boyer-Moore-Horspool", bmh_search, "#2ca02c", "D", "--"),
        ("Rabin-Karp Rolling Hash", rabin_karp_search, "#ff7f0e", "^", ":"),
    ]
    rows = []
    for rkey, _ in regimes:
        for n in sizes:
            instances = [gen_case(n, rkey, 4903 + k * 53 + n) for k in range(5)]
            per_algo = {aname: [] for aname, *_ in algos}
            for t, p in instances:
                ref = None
                for aname, afn, *_ in algos:
                    t_ms, res = measure(afn, t, p)
                    if ref is None:
                        ref = res
                    else:
                        assert res == ref, f"Mismatch {aname}"
                    per_algo[aname].append(t_ms)
            for aname, *_ in algos:
                qs = statistics.quantiles(per_algo[aname], n=4, method="inclusive")
                rows.append({
                    "regime": rkey, "n": n, "algorithm": aname,
                    "p25_ms": round(qs[0], 4), "median_ms": round(qs[1], 4), "p75_ms": round(qs[2], 4),
                })

    with open(os.path.join(ROOT, "data", "benchmark_results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "data", "benchmark_summary.json"), "w") as f:
        json.dump(rows, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, (rkey, rtitle) in zip(axes, regimes):
        for aname, _, color, marker, ls in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == aname]
            xs = [r["n"] for r in sub]
            ys = [r["median_ms"] for r in sub]
            yerr_lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in sub]
            yerr_hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in sub]
            ax.errorbar(xs, ys, yerr=[yerr_lo, yerr_hi], label=aname, color=color,
                        marker=marker, linestyle=ls, linewidth=2, capsize=3, alpha=0.9)
        ax.set_title(rtitle, fontweight="bold")
        ax.set_xlabel("Text Length n (log scale)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.xaxis.set_major_locator(FixedLocator(sizes))
        ax.xaxis.set_major_formatter(FixedFormatter(["2k", "5k", "10k", "20k", "40k"]))
        ax.minorticks_off()
        ax.grid(True, which="major", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), frameon=True)
    fig.suptitle("Exact String Matching Scaling (V2): 5-Instance Median & True IQR", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(os.path.join(ROOT, "assets", "benchmark.png"), dpi=160)
    print(f"P03 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
