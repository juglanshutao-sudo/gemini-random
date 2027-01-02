"""Run P03 Edit Distance V2 benchmark with real Myers bit-parallel & tracemalloc peak memory."""
import json, os, time, tracemalloc
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from edit_algos import make_pair, wagner_fischer_full, myers_bit_parallel, hirschberg_align, ukkonen_banded

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}

def main():
    os.makedirs("results", exist_ok=True)
    algos = [
        ("Wagner-Fischer", wagner_fischer_full),
        ("Myers (Bit-Par)", myers_bit_parallel),
        ("Hirschberg (Align)", lambda a, b: hirschberg_align(a, b)[0]),
        ("Ukkonen Banded", ukkonen_banded),
    ]
    ns = [80, 160, 260, 380]
    scale_ms = {k: {"med": [], "p25": [], "p75": []} for k, _ in algos}
    for n in ns:
        tm = {k: [] for k, _ in algos}
        for s in range(8):
            a, b = make_pair(n, 0.04, seed=100 + n + s)
            for k, fn in algos:
                t0 = time.perf_counter()
                fn(a, b)
                tm[k].append((time.perf_counter() - t0) * 1e3)
        for k, _ in algos:
            q = qstats(tm[k])
            for fld in ("med", "p25", "p75"):
                scale_ms[k][fld].append(q[fld])

    rates = [0.01, 0.05, 0.15, 0.35]
    rate_ms = {k: {"med": [], "p25": [], "p75": []} for k, _ in algos}
    for r in rates:
        tm = {k: [] for k, _ in algos}
        for s in range(8):
            a, b = make_pair(240, r, seed=300 + int(r * 100) + s)
            for k, fn in algos:
                t0 = time.perf_counter()
                fn(a, b)
                tm[k].append((time.perf_counter() - t0) * 1e3)
        for k, _ in algos:
            q = qstats(tm[k])
            for fld in ("med", "p25", "p75"):
                rate_ms[k][fld].append(q[fld])

    # Real peak allocation via tracemalloc at n=380, 4% edit rate
    a_m, b_m = make_pair(380, 0.04, seed=999)
    peak_bytes = {}
    for k, fn in algos:
        tracemalloc.start()
        fn(a_m, b_m)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_bytes[k] = int(peak)

    metrics = {"ns": ns, "rates": rates, "scale_ms": scale_ms, "rate_ms": rate_ms, "peak_bytes_n380_4pct": peak_bytes}
    with open("results/edit_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    colors = {"Wagner-Fischer": "#dc2626", "Myers (Bit-Par)": "#2563eb", "Hirschberg (Align)": "#ea580c", "Ukkonen Banded": "#16a34a"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Edit Distance V2: Wagner-Fischer vs Myers Bit-Parallel vs Hirschberg vs Ukkonen (g22b P03)", fontsize=11.5, fontweight="bold")

    ax = axes[0]
    for k, _ in algos:
        ax.plot(ns, scale_ms[k]["med"], "-o", lw=2, ms=5, color=colors[k], label=k)
        ax.fill_between(ns, scale_ms[k]["p25"], scale_ms[k]["p75"], color=colors[k], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_yticks([0.05, 0.1, 0.5, 1, 5, 10, 20, 50])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("Sequence Length n (4% edit rate, 8 seeds)")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("A. Length Scaling", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1]
    rp = [r * 100 for r in rates]
    for k, _ in algos:
        ax.plot(rp, rate_ms[k]["med"], "-s", lw=2, ms=5, color=colors[k], label=k)
        ax.fill_between(rp, rate_ms[k]["p25"], rate_ms[k]["p75"], color=colors[k], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(rp)
    ax.set_xlabel("Mutation Rate (%) (n=240, 8 seeds)")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("B. Edit-Distance Sensitivity", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    ax = axes[2]
    names = [k for k, _ in algos]
    kb = [peak_bytes[k] / 1024.0 for k in names]
    bars = ax.barh(range(len(names)), kb, color=[colors[k] for k in names], alpha=0.88)
    ax.set_xscale("log")
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=8.5)
    ax.set_xlim(1, max(kb) * 18)
    ax.set_xlabel("Measured Peak Allocation (KiB, tracemalloc, Log)")
    ax.set_title("C. Measured Peak RAM (n=380, 4% edit)", fontsize=10, fontweight="bold")
    for b_i, val in zip(bars, kb):
        ax.text(val * 1.2, b_i.get_y() + b_i.get_height() / 2, f"{val:,.1f} KiB", va="center", fontsize=8, fontweight="bold")
    ax.grid(alpha=0.25, which="both", axis="x")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, -0.05))
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig("results/edit_benchmark.png", dpi=160, bbox_inches="tight")
    print("P03 V2 benchmark done.")

if __name__ == "__main__":
    main()
