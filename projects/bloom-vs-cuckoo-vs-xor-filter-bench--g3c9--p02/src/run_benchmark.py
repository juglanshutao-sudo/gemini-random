"""Benchmark Bloom, Counting Bloom, Cuckoo8b, Cuckoo12b (matched FPR), and Xor8 (V2)."""
from __future__ import annotations
import csv
import json
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from filters import StandardBloomFilter, CountingBloomFilter, CuckooFilter, Xor8Filter


def _median_query_us(flt, neg_keys, repeats: int = 5) -> Tuple[int, float]:
    # Warmup
    fp = sum(1 for k in neg_keys if flt.contains(k))
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fp = sum(1 for k in neg_keys if flt.contains(k))
        times.append(((time.perf_counter() - t0) * 1e6) / len(neg_keys))
    return fp, statistics.median(times)


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes = [500, 2000, 5000]
    n_neg = 20000
    neg_keys = [f"neg-probe-{i}".encode() for i in range(n_neg)]

    rows = []
    for n in sizes:
        pos_keys = [f"pos-item-{n}-{i}".encode() for i in range(n)]
        configs = [
            ("StandardBloom", True, False, lambda: StandardBloomFilter(n, target_fpr=1.0 / 256.0)),
            ("CountingBloom4b", True, True, lambda: CountingBloomFilter(n, target_fpr=1.0 / 256.0)),
            ("Cuckoo8b", True, True, lambda: CuckooFilter(n, fp_bits=8, bucket_size=4, target_load=0.85)),
            ("Cuckoo11b(MatchedFPR)", True, True, lambda: CuckooFilter(n, fp_bits=11, bucket_size=4, target_load=0.85)),
            ("Xor8Static", False, False, None),
        ]
        for name, mutable, deletable, factory in configs:
            t0 = time.perf_counter()
            if name == "Xor8Static":
                flt = Xor8Filter(pos_keys)
                inserted = n
            else:
                flt = factory()
                inserted = 0
                for k in pos_keys:
                    res = flt.add(k)
                    inserted += 1 if (res is None or res) else 0
            build_ms = (time.perf_counter() - t0) * 1000.0
            fn = sum(1 for k in pos_keys if not flt.contains(k))
            fp, q_us = _median_query_us(flt, neg_keys, repeats=5)
            rows.append({
                "n": n, "filter": name, "mutable": mutable, "deletable": deletable,
                "bits_per_key": round(flt.memory_bits() / max(1, inserted), 2),
                "empirical_fpr": round(fp / n_neg, 5),
                "theoretical_fpr": round(flt.theoretical_fpr(), 5),
                "false_negatives": fn,
                "build_ms": round(build_ms, 2),
                "neg_query_us_median": round(q_us, 3),
            })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": rows}, f, indent=2)
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    r5k = [r for r in rows if r["n"] == 5000]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8), dpi=150)
    names = [r["filter"] for r in r5k]
    bpk = [r["bits_per_key"] for r in r5k]
    fpr = [r["empirical_fpr"] * 100.0 for r in r5k]
    qus = [r["neg_query_us_median"] for r in r5k]
    cols = ["#2980b9", "#8e44ad", "#e67e22", "#d35400", "#16a085"]
    offsets = [(8, 8), (-65, 10), (8, -4), (8, -14), (-20, -18)]

    axes[0].scatter(bpk, fpr, s=150, c=cols, edgecolors="#222222", zorder=3)
    for x, y, nm, off in zip(bpk, fpr, names, offsets):
        axes[0].annotate(nm, (x, y), textcoords="offset points", xytext=off, fontsize=8.5)
    axes[0].set_xlabel("Space Cost (bits / key)")
    axes[0].set_ylabel("Empirical False Positive Rate (%)")
    axes[0].set_title("Space vs. Empirical FPR (N = 5,000, Matched ~0.39% + Cuckoo8b)")
    axes[0].grid(True, alpha=0.25)

    bars = axes[1].bar(range(len(names)), qus, color=cols, edgecolor="#222222")
    axes[1].set_xticks(range(len(names)))
    axes[1].set_xticklabels(names, rotation=18, ha="right", fontsize=8.5)
    for b, val in zip(bars, qus):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 0.06, f"{val:.2f} us", ha="center", va="bottom", fontsize=8.5)
    axes[1].set_ylabel("Median Negative Lookup Latency (us / query)")
    axes[1].set_title("Negative Query Latency (5 repeats, N = 5,000)")
    axes[1].grid(True, axis="y", alpha=0.25)

    fig.suptitle("Probabilistic Set Membership Filters (V2): Occupancy-Aware FPR & Matched Operating Point", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "filter_pareto.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P02 V2 benchmark complete: {len(rows)} rows written.")


if __name__ == "__main__":
    main()
