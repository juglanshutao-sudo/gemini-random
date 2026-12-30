import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cardinality import HyperLogLog, LogLog, LinearCounting, KMV

def run_benchmark():
    # Extended to 160,000 to clearly expose LinearCounting bitmap saturation past 8192*ln(8192) ~ 73.8k
    cardinalities = [200, 1000, 5000, 20000, 80000, 160000]
    seeds = list(range(1, 16))  # 15 truly independent seeds
    factories = {
        "HyperLogLog(p=10)": lambda s: HyperLogLog(p=10, seed=s),
        "LogLog+LC(p=10)": lambda s: LogLog(p=10, seed=s, small_range_lc=True),
        "LinearCounting(8192b)": lambda s: LinearCounting(num_bits=8192, seed=s),
        "KMV(k=128)": lambda s: KMV(k=128, seed=s),
    }
    results = {"cardinalities": cardinalities, "methods": {}}
    for mname, fn in factories.items():
        rows = []
        for n in cardinalities:
            errs, ts = [], []
            for sd in seeds:
                sk = fn(sd)
                t0 = time.perf_counter()
                for x in range(n):
                    sk.add(x)
                t_ingest = (time.perf_counter() - t0) * 1000.0
                est = sk.estimate()
                ts.append(t_ingest / n * 1000.0)  # microseconds per element
                errs.append(abs(est - n) / n)
            rows.append({
                "n": n,
                "rel_err_median": float(np.median(errs)),
                "rel_err_iqr": float(np.percentile(errs, 75) - np.percentile(errs, 25)),
                "rel_err_mean": float(np.mean(errs)),
                "rel_err_std": float(np.std(errs)),
                "us_per_elem_median": float(np.median(ts)),
            })
        results["methods"][mname] = rows

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.9), dpi=140)
    colors = {"HyperLogLog(p=10)": "#1f77b4", "LogLog+LC(p=10)": "#ff7f0e", "LinearCounting(8192b)": "#d62728", "KMV(k=128)": "#2ca02c"}
    markers = {"HyperLogLog(p=10)": "o", "LogLog+LC(p=10)": "s", "LinearCounting(8192b)": "^", "KMV(k=128)": "D"}

    ax = axes[0]
    for mname in factories:
        ys = [r["rel_err_median"] for r in results["methods"][mname]]
        es = [r["rel_err_iqr"] / 2.0 for r in results["methods"][mname]]
        ax.errorbar(cardinalities, ys, yerr=es, marker=markers[mname], color=colors[mname], linewidth=2, capsize=3, label=mname)
    ax.axhline(1.04 / np.sqrt(1024), color="#1f77b4", linestyle=":", alpha=0.6, label="HLL Theory RSE (3.25%)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(cardinalities); ax.set_xticklabels(["200", "1k", "5k", "20k", "80k", "160k"]); ax.minorticks_off()
    ax.set_ylim(3e-4, 1.5)
    ax.set_title("A. Relative Error vs Cardinality (15 seeds, Median ± IQR/2)")
    ax.set_xlabel("Distinct Elements N (log)")
    ax.set_ylabel("|Est - N| / N (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", fontsize=8, framealpha=0.92)

    ax = axes[1]
    for mname in factories:
        us = [r["us_per_elem_median"] for r in results["methods"][mname]]
        ax.plot(cardinalities, us, marker=markers[mname], color=colors[mname], linewidth=2, label=mname)
    ax.set_xscale("log")
    ax.set_xticks(cardinalities); ax.set_xticklabels(["200", "1k", "5k", "20k", "80k", "160k"]); ax.minorticks_off()
    ax.set_title("B. Per-Element Ingestion Latency (µs / elem)")
    ax.set_xlabel("Distinct Elements N (log)")
    ax.set_ylabel("Median Latency (µs / element)")
    ax.set_ylim(0, max(r["us_per_elem_median"] for m in factories for r in results["methods"][m]) * 1.25)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.92)

    fig.suptitle("Streaming Cardinality Sketches at ~1 KB Logical Payload (V2: Independent Seeds + Saturation)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P04 V2 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
