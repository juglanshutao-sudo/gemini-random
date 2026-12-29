"""Run P03 Sorting Algorithms V2 benchmark across 6 distributions (incl. anti_qsort) with warmup median timing."""

from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sorting_algos import (
    generate_distribution,
    lsd_radix_sort,
    pdqsort,
    quicksort_3way,
    timsort_instrumented,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def run() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    n = 4000
    seeds = [0, 1, 2, 3, 4]
    dists = ["uniform", "nearly_sorted", "pipe_organ", "zipf_duplicates", "reversed", "anti_qsort"]
    algos = [
        ("Quicksort-3Way", quicksort_3way),
        ("PDQSort", pdqsort),
        ("Timsort-Py", timsort_instrumented),
        ("LSD-Radix256", lsd_radix_sort),
    ]

    summary = {}
    rows = []
    for dist in dists:
        summary[dist] = {}
        for aname, fn in algos:
            comps, writes, times_ms = [], [], []
            for s in seeds:
                data = generate_distribution(dist, n, seed=s)
                # Warmup + median of 3 runs to eliminate GC jitter
                fn(data)
                rep_t = []
                out, cnt = None, None
                for _ in range(3):
                    t0 = time.perf_counter()
                    out, cnt = fn(data)
                    rep_t.append((time.perf_counter() - t0) * 1000.0)
                assert out == sorted(data), f"{aname} failed on {dist}"
                comps.append(cnt.comps)
                writes.append(cnt.writes)
                times_ms.append(float(np.median(rep_t)))
            entry = {
                "comps_mean": float(np.mean(comps)),
                "comps_std": float(np.std(comps, ddof=1)),
                "writes_mean": float(np.mean(writes)),
                "runtime_ms_median": float(np.median(times_ms)),
                "runtime_ms_std": float(np.std(times_ms, ddof=1)),
            }
            summary[dist][aname] = entry
            rows.append({
                "distribution": dist,
                "algorithm": aname,
                "comps_mean": round(entry["comps_mean"], 1),
                "writes_mean": round(entry["writes_mean"], 1),
                "runtime_ms_median": round(entry["runtime_ms_median"], 3),
                "runtime_ms_std": round(entry["runtime_ms_std"], 3),
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    x = np.arange(len(dists))
    width = 0.2
    colors = {"Quicksort-3Way": "#d62728", "PDQSort": "#1f77b4", "Timsort-Py": "#2ca02c", "LSD-Radix256": "#ff7f0e"}

    for idx, (aname, _) in enumerate(algos):
        c_vals = [summary[d][aname]["comps_mean"] / 1000.0 for d in dists]
        w_vals = [summary[d][aname]["writes_mean"] / 1000.0 for d in dists]
        t_vals = [summary[d][aname]["runtime_ms_median"] for d in dists]
        t_errs = [summary[d][aname]["runtime_ms_std"] for d in dists]
        axes[0].bar(x + (idx - 1.5) * width, c_vals, width, label=aname, color=colors[aname])
        axes[1].bar(x + (idx - 1.5) * width, w_vals, width, label=aname, color=colors[aname])
        axes[2].bar(x + (idx - 1.5) * width, t_vals, width, yerr=t_errs, capsize=2, label=aname, color=colors[aname])

    for ax, ylabel, title in [
        (axes[0], "Comparisons (thousands)", "Comparisons (LSD-Radix=0 non-comp)"),
        (axes[1], "Array Writes (thousands)", "Symmetric Array Writes"),
        (axes[2], "Median Runtime (ms)", "Warmed Median Runtime (n=4000, 5 seeds)"),
    ]:
        ax.set_xticks(x)
        ax.set_xticklabels(dists, rotation=22, ha="right", fontsize=8.5)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(fontsize=7.8)
    fig.suptitle("Sorting Algorithms Across Structured & Adversarial Distributions (incl. Median-of-3 Killer)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "sorting_bench.png", dpi=150)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    out = run()
    for d, v in out.items():
        print(f"=== {d} ===")
        for a, m in v.items():
            print(f"  {a:15s} comps={m['comps_mean']:8.1f} writes={m['writes_mean']:8.1f} ms={m['runtime_ms_median']:6.3f}")
