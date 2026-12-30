import json, os, time
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sketches import CountMinSketch, CountSketch, MisraGries, SpaceSaving

def gen_zipf_stream(n_items=20000, universe=3000, alpha=1.2, seed=42):
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, universe + 1, dtype=float)
    probs = ranks ** (-alpha)
    probs /= probs.sum()
    return rng.choice(universe, size=n_items, p=probs).tolist()

def run_benchmark():
    alphas = [0.8, 1.1, 1.4, 1.7]
    seeds = [42, 43, 44, 45, 46]
    n_events = 20000
    results = {}

    for alpha in alphas:
        results[f"zipf_{alpha}"] = {}
        # Matched ~512-slot budget: CMS/CS 5x102=510 counters + 20 heap; MG 256 pairs; SS 170 triples (~510 slots)
        factories = {
            "CountMin(5x102)": lambda: CountMinSketch(width=102, depth=5, top_k_size=20),
            "CountSketch(5x102)": lambda: CountSketch(width=102, depth=5, top_k_size=20),
            "MisraGries(256)": lambda: MisraGries(capacity=256),
            "SpaceSaving(170)": lambda: SpaceSaving(capacity=170),
        }
        acc = {name: {"rel": [], "max_rel": [], "rec": [], "ms": []} for name in factories}
        for s in seeds:
            stream = gen_zipf_stream(n_events, universe=3000, alpha=alpha, seed=s)
            exact = Counter(stream)
            top20_true = [k for k, _ in exact.most_common(20)]
            top20_set = set(top20_true)
            for name, make_sk in factories.items():
                sk = make_sk()
                t0 = time.perf_counter()
                for x in stream:
                    sk.update(x)
                ingest_ms = (time.perf_counter() - t0) * 1000.0
                rel_errs = [abs(sk.query(k) - exact[k]) / exact[k] for k in top20_true]
                pred_top20 = {k for k, _ in sk.top_k(20)}
                acc[name]["rel"].append(float(np.mean(rel_errs)))
                acc[name]["max_rel"].append(float(np.max(rel_errs)))
                acc[name]["rec"].append(len(pred_top20 & top20_set) / 20.0)
                acc[name]["ms"].append(ingest_ms)
        for name in factories:
            results[f"zipf_{alpha}"][name] = {
                "top20_mean_rel_err": round(float(np.mean(acc[name]["rel"])), 5),
                "top20_max_rel_err": round(float(np.mean(acc[name]["max_rel"])), 5),
                "top20_recall": round(float(np.mean(acc[name]["rec"])), 4),
                "median_ingest_ms": round(float(np.median(acc[name]["ms"])), 2),
                "iqr_ingest_ms": round(float(np.percentile(acc[name]["ms"], 75) - np.percentile(acc[name]["ms"], 25)), 2),
            }

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w") as f:
        json.dump({"n_events": n_events, "seeds": len(seeds), "results": results}, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), dpi=160)
    a_names = ["CountMin(5x102)", "CountSketch(5x102)", "MisraGries(256)", "SpaceSaving(170)"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    markers = ["o", "s", "^", "D"]
    floor = 1e-5
    for idx, name in enumerate(a_names):
        raw_ys = [results[f"zipf_{a}"][name]["top20_mean_rel_err"] for a in alphas]
        ys = [max(v, floor) for v in raw_ys]
        ax1.plot(alphas, ys, marker=markers[idx], color=colors[idx], linewidth=2.0, label=name)
        for a, rv in zip(alphas, raw_ys):
            if rv == 0.0:
                ax1.annotate("0.0 (exact)", (a, floor), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.5, color=colors[idx], fontweight="bold")
    ax1.set_yscale("log")
    ax1.set_ylim(5e-6, 1.5)
    ax1.set_xlabel(r"Zipf Skew Parameter $\alpha$ (5 seeds, 20k events)")
    ax1.set_ylabel("Top-20 Mean Relative Error (log, floor=1e-5)")
    ax1.set_title("A. Heavy-Hitter Error (Matched ~510-Slot Budget, No Cache)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, which="both", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    x = np.arange(len(alphas))
    w = 0.19
    for idx, name in enumerate(a_names):
        ms = [results[f"zipf_{a}"][name]["median_ingest_ms"] for a in alphas]
        iqr = [results[f"zipf_{a}"][name]["iqr_ingest_ms"] / 2.0 for a in alphas]
        ax2.bar(x + (idx - 1.5) * w, ms, yerr=iqr, capsize=3, width=w, color=colors[idx], label=name)
    ax2.set_xticks(x)
    ax2.set_xticklabels([rf"$\alpha={a}$" for a in alphas])
    ax2.set_ylabel("20k-Event Stream Ingest Time (ms, median ± IQR/2)")
    ax2.set_title("B. True Uncached Stream Update Throughput", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 V2 benchmark complete:", json.dumps(results))

if __name__ == "__main__":
    run_benchmark()
