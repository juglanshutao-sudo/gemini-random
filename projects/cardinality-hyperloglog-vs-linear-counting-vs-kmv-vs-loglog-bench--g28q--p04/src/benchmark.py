import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cardinality import HyperLogLog, LogLog, LinearCounting, KMV

def run_benchmark():
    cardinalities = [200, 1000, 5000, 20000, 80000]
    seeds = [101, 202, 303, 404, 505]
    # Matched ~1 KB payload budget: HLL(1024 B), LogLog(1024 B), LinearCounting(8192 bits = 1024 B), KMV(128x8 B = 1024 B)
    factories = {
        "HyperLogLog(1KB)": lambda s: HyperLogLog(p=10, seed=s),
        "LogLog(1KB)": lambda s: LogLog(p=10, seed=s),
        "LinearCounting(1KB)": lambda s: LinearCounting(num_bits=8192, seed=s),
        "KMV(k=128,1KB)": lambda s: KMV(k=128, seed=s),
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
                est = sk.estimate()
                ts.append((time.perf_counter() - t0) * 1000.0)
                errs.append(abs(est - n) / n)
            rows.append({
                "n": n,
                "rel_err_mean": float(np.mean(errs)),
                "rel_err_std": float(np.std(errs)),
                "time_ms_median": float(np.median(ts)),
            })
        results["methods"][mname] = rows

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=140)
    colors = {"HyperLogLog(1KB)": "#1f77b4", "LogLog(1KB)": "#ff7f0e", "LinearCounting(1KB)": "#d62728", "KMV(k=128,1KB)": "#2ca02c"}
    markers = {"HyperLogLog(1KB)": "o", "LogLog(1KB)": "s", "LinearCounting(1KB)": "^", "KMV(k=128,1KB)": "D"}

    ax = axes[0]
    for mname in factories:
        ys = [r["rel_err_mean"] for r in results["methods"][mname]]
        es = [r["rel_err_std"] for r in results["methods"][mname]]
        ax.errorbar(cardinalities, ys, yerr=es, marker=markers[mname], color=colors[mname], linewidth=2, capsize=3, label=mname)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("A. Relative Error vs True Cardinality (1 KB Budget, 5 seeds)")
    ax.set_xlabel("Distinct Elements N (log)")
    ax.set_ylabel("Mean |Est - N| / N (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    for mname in factories:
        ts = [r["time_ms_median"] for r in results["methods"][mname]]
        ax.loglog(cardinalities, ts, marker=markers[mname], color=colors[mname], linewidth=2, label=mname)
    ax.set_title("B. Ingestion Runtime Scaling (Median ms)")
    ax.set_xlabel("Distinct Elements N (log)")
    ax.set_ylabel("Runtime ms (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    fig.suptitle("Streaming Cardinality Sketches at Matched 1 KB Memory Budget (V1)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P04 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
