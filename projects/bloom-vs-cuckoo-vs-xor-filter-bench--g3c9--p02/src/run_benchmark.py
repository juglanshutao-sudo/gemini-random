"""Benchmark Bloom, Counting Bloom, Cuckoo, and Xor8 filters across set sizes."""
from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from filters import StandardBloomFilter, CountingBloomFilter, CuckooFilter, Xor8Filter


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes = [500, 2000, 5000]
    n_neg = 20000
    neg_keys = [f"neg-probe-{i}".encode() for i in range(n_neg)]

    rows = []
    for n in sizes:
        pos_keys = [f"pos-item-{n}-{i}".encode() for i in range(n)]

        # 1. Standard Bloom (matched to Xor8 ~0.39% FPR)
        t0 = time.perf_counter()
        bf = StandardBloomFilter(n, target_fpr=1.0 / 256.0)
        for k in pos_keys:
            bf.add(k)
        build_ms = (time.perf_counter() - t0) * 1000.0
        fn = sum(1 for k in pos_keys if not bf.contains(k))
        t1 = time.perf_counter()
        fp = sum(1 for k in neg_keys if bf.contains(k))
        q_us = ((time.perf_counter() - t1) * 1e6) / n_neg
        rows.append({
            "n": n, "filter": "StandardBloom", "mutable": True, "deletable": False,
            "bits_per_key": round(bf.memory_bits() / n, 2),
            "empirical_fpr": round(fp / n_neg, 5),
            "theoretical_fpr": round(bf.theoretical_fpr(), 5),
            "false_negatives": fn,
            "build_ms": round(build_ms, 2),
            "neg_query_us": round(q_us, 3),
        })

        # 2. Counting Bloom
        t0 = time.perf_counter()
        cbf = CountingBloomFilter(n, target_fpr=1.0 / 256.0)
        for k in pos_keys:
            cbf.add(k)
        build_ms = (time.perf_counter() - t0) * 1000.0
        fn = sum(1 for k in pos_keys if not cbf.contains(k))
        t1 = time.perf_counter()
        fp = sum(1 for k in neg_keys if cbf.contains(k))
        q_us = ((time.perf_counter() - t1) * 1e6) / n_neg
        rows.append({
            "n": n, "filter": "CountingBloom4b", "mutable": True, "deletable": True,
            "bits_per_key": round(cbf.memory_bits() / n, 2),
            "empirical_fpr": round(fp / n_neg, 5),
            "theoretical_fpr": round(cbf.theoretical_fpr(), 5),
            "false_negatives": fn,
            "build_ms": round(build_ms, 2),
            "neg_query_us": round(q_us, 3),
        })

        # 3. Cuckoo Filter
        t0 = time.perf_counter()
        cf = CuckooFilter(n, bucket_size=4, target_load=0.85)
        inserted = sum(1 for k in pos_keys if cf.add(k))
        build_ms = (time.perf_counter() - t0) * 1000.0
        fn = sum(1 for k in pos_keys if not cf.contains(k))
        t1 = time.perf_counter()
        fp = sum(1 for k in neg_keys if cf.contains(k))
        q_us = ((time.perf_counter() - t1) * 1e6) / n_neg
        rows.append({
            "n": n, "filter": "Cuckoo8b", "mutable": True, "deletable": True,
            "bits_per_key": round(cf.memory_bits() / max(1, inserted), 2),
            "empirical_fpr": round(fp / n_neg, 5),
            "theoretical_fpr": round(cf.theoretical_fpr(), 5),
            "false_negatives": fn,
            "build_ms": round(build_ms, 2),
            "neg_query_us": round(q_us, 3),
        })

        # 4. Static Xor8 Filter
        t0 = time.perf_counter()
        xf = Xor8Filter(pos_keys)
        build_ms = (time.perf_counter() - t0) * 1000.0
        fn = sum(1 for k in pos_keys if not xf.contains(k))
        t1 = time.perf_counter()
        fp = sum(1 for k in neg_keys if xf.contains(k))
        q_us = ((time.perf_counter() - t1) * 1e6) / n_neg
        rows.append({
            "n": n, "filter": "Xor8Static", "mutable": False, "deletable": False,
            "bits_per_key": round(xf.memory_bits() / n, 2),
            "empirical_fpr": round(fp / n_neg, 5),
            "theoretical_fpr": round(xf.theoretical_fpr(), 5),
            "false_negatives": fn,
            "build_ms": round(build_ms, 2),
            "neg_query_us": round(q_us, 3),
        })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": rows}, f, indent=2)

    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Plot for N=5000: Space vs Empirical FPR & Query Latency
    r5k = [r for r in rows if r["n"] == 5000]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=150)
    names = [r["filter"] for r in r5k]
    bpk = [r["bits_per_key"] for r in r5k]
    fpr = [r["empirical_fpr"] * 100.0 for r in r5k]
    qus = [r["neg_query_us"] for r in r5k]
    cols = ["#2980b9", "#8e44ad", "#e67e22", "#16a085"]

    axes[0].scatter(bpk, fpr, s=160, c=cols, edgecolors="#222222", zorder=3)
    for x, y, nm in zip(bpk, fpr, names):
        axes[0].annotate(nm, (x, y), textcoords="offset points", xytext=(6, 6), fontsize=9)
    axes[0].set_xlabel("Space Cost (bits / key)")
    axes[0].set_ylabel("Empirical False Positive Rate (%)")
    axes[0].set_title("Space vs. Empirical FPR (N = 5,000, 20k Probes)")
    axes[0].grid(True, alpha=0.25)

    bars = axes[1].bar(names, qus, color=cols, edgecolor="#222222")
    for b, val in zip(bars, qus):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f} us", ha="center", va="bottom", fontsize=9)
    axes[1].set_ylabel("Negative Lookup Latency (us / query)")
    axes[1].set_title("Negative Query Latency (N = 5,000)")
    axes[1].grid(True, axis="y", alpha=0.25)

    fig.suptitle("Probabilistic Set Membership Filters: Bloom vs Counting vs Cuckoo vs Xor8", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "filter_pareto.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P02 benchmark complete: {len(rows)} rows written.")


if __name__ == "__main__":
    main()
