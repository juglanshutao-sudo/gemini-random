import json, os, time
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sketches import CountMinSketch, CountSketch, MisraGries, SpaceSaving

def gen_zipf_stream(n_items=25000, universe=4000, alpha=1.2, seed=42):
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, universe + 1, dtype=float)
    probs = ranks ** (-alpha)
    probs /= probs.sum()
    return rng.choice(universe, size=n_items, p=probs).tolist()

def run_benchmark():
    alphas = [0.8, 1.1, 1.4, 1.7]
    budget = 512  # Equal total counter slots: CMS/CS use depth=4, width=128; MG/SS use capacity=512 (or 256 pairs)
    results = {}

    for alpha in alphas:
        stream = gen_zipf_stream(20000, universe=3000, alpha=alpha, seed=42)
        exact = Counter(stream)
        top20_true = [k for k, _ in exact.most_common(20)]
        top20_set = set(top20_true)
        results[f"zipf_{alpha}"] = {}

        factories = {
            "CountMin(4x128)": lambda: CountMinSketch(width=128, depth=4),
            "CountSketch(4x128)": lambda: CountSketch(width=128, depth=4),
            "MisraGries(256)": lambda: MisraGries(capacity=256),
            "SpaceSaving(256)": lambda: SpaceSaving(capacity=256),
        }
        for name, make_sk in factories.items():
            sk = make_sk()
            t0 = time.perf_counter()
            for x in stream:
                sk.update(x)
            ingest_ms = (time.perf_counter() - t0) * 1000.0
            # Evaluate Top-20 relative error & Top-20 recall
            rel_errs = [abs(sk.query(k) - exact[k]) / exact[k] for k in top20_true]
            # For CMS/CS rank all seen keys to compute top-20 recall
            if hasattr(sk, "top_k"):
                pred_top20 = {k for k, _ in sk.top_k(20)}
            else:
                pred_top20 = {k for k, _ in sorted(((k, sk.query(k)) for k in exact.keys()), key=lambda kv: kv[1], reverse=True)[:20]}
            recall = len(pred_top20 & top20_set) / 20.0
            results[f"zipf_{alpha}"][name] = {
                "top20_mean_rel_err": round(float(np.mean(rel_errs)), 5),
                "top20_max_rel_err": round(float(np.max(rel_errs)), 5),
                "top20_recall": round(recall, 4),
                "ingest_ms": round(ingest_ms, 2),
            }

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w") as f:
        json.dump(results, f, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=160)
    a_names = ["CountMin(4x128)", "CountSketch(4x128)", "MisraGries(256)", "SpaceSaving(256)"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    markers = ["o", "s", "^", "D"]

    for idx, name in enumerate(a_names):
        ys = [max(results[f"zipf_{a}"][name]["top20_mean_rel_err"], 1e-5) for a in alphas]
        ax1.plot(alphas, ys, marker=markers[idx], color=colors[idx], linewidth=2.0, label=name)
    ax1.set_yscale("log")
    ax1.set_xlabel(r"Zipf Skew Parameter $\alpha$")
    ax1.set_ylabel("Top-20 Mean Relative Error (log scale)")
    ax1.set_title("A. Heavy-Hitter Point-Query Error vs Skew (Equal Memory)", fontsize=11, fontweight="bold")
    ax1.grid(True, which="both", linestyle=":", alpha=0.45)
    ax1.legend(fontsize=8.5, loc="lower left")

    x = np.arange(len(alphas))
    w = 0.19
    for idx, name in enumerate(a_names):
        ms = [results[f"zipf_{a}"][name]["ingest_ms"] for a in alphas]
        ax2.bar(x + (idx - 1.5) * w, ms, width=w, color=colors[idx], label=name)
    ax2.set_xticks(x)
    ax2.set_xticklabels([rf"$\alpha={a}$" for a in alphas])
    ax2.set_ylabel("20k-Event Stream Ingest Time (ms)")
    ax2.set_title("B. Stream Update Wall-Clock Runtime", fontsize=11, fontweight="bold")
    ax2.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax2.legend(fontsize=8.5, loc="upper right")

    fig.tight_layout()
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 benchmark complete:", json.dumps(results))

if __name__ == "__main__":
    run_benchmark()
