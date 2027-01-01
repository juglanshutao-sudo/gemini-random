"""Benchmark P02: Smith-Waterman & Gotoh Affine-Gap Local Alignment Scaling Lab."""

from __future__ import annotations
import csv
import json
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from src.align_algos import sw_gotoh_affine, sw_linear_gap, sw_gotoh_banded, sw_gotoh_xdrop

BASE = Path(__file__).resolve().parents[1]
DNA = "ACGT"


def gen_homolog_90(n: int, rng: random.Random) -> tuple[str, str]:
    a = [rng.choice(DNA) for _ in range(n)]
    b = []
    for ch in a:
        r = rng.random()
        if r < 0.90:
            b.append(ch)
        elif r < 0.96:
            b.append(rng.choice(DNA))
        elif r < 0.98:
            b.append(ch)
            b.append(rng.choice(DNA))
        # else deletion
    return "".join(a), "".join(b[:n])


def gen_indel_burst(n: int, rng: random.Random) -> tuple[str, str]:
    """Long contiguous 20bp insertion/deletion burst to stress fixed narrow bands."""
    a = [rng.choice(DNA) for _ in range(n)]
    mid = n // 3
    burst = [rng.choice(DNA) for _ in range(22)]
    b = a[:mid] + burst + a[mid:]
    return "".join(a), "".join(b[: n + 22])


def gen_divergent_random(n: int, rng: random.Random) -> tuple[str, str]:
    return "".join(rng.choice(DNA) for _ in range(n)), "".join(rng.choice(DNA) for _ in range(n))


def run() -> None:
    regimes = [
        ("homolog_90", "90% Identity Homologs", gen_homolog_90),
        ("indel_burst", "22bp Indel Burst (Affine Stress)", gen_indel_burst),
        ("random_dna", "Divergent Random DNA", gen_divergent_random),
    ]
    sizes = [60, 120, 220, 360]
    algos = [
        ("gotoh_exact", lambda a, b: sw_gotoh_affine(a, b)),
        ("sw_linear", lambda a, b: sw_linear_gap(a, b)),
        ("gotoh_banded16", lambda a, b: sw_gotoh_banded(a, b, band=16)),
        ("gotoh_xdrop18", lambda a, b: sw_gotoh_xdrop(a, b, xdrop=18)),
    ]
    rows = []
    summary = {}
    for reg_key, _, gen_fn in regimes:
        summary[reg_key] = {k: [] for k, _ in algos}
        for n in sizes:
            pairs = [gen_fn(n, random.Random(2000 + n * 17 + inst)) for inst in range(4)]
            exact_scores = [sw_gotoh_affine(a, b) for a, b in pairs]
            for alg_key, fn in algos:
                times = []
                recalls = []
                for idx, (a, b) in enumerate(pairs):
                    for _ in range(3):
                        t0 = time.perf_counter()
                        sc = fn(a, b)
                        times.append((time.perf_counter() - t0) * 1000.0)
                    ref = exact_scores[idx]
                    recalls.append((sc / ref) if ref > 0 else 1.0)
                times.sort()
                row = {
                    "regime": reg_key,
                    "n": n,
                    "algorithm": alg_key,
                    "median_ms": round(statistics.median(times), 4),
                    "p25_ms": round(times[len(times) // 4], 4),
                    "p75_ms": round(times[(3 * len(times)) // 4], 4),
                    "score_ratio_med": round(statistics.median(recalls), 4),
                }
                rows.append(row)
                summary[reg_key][alg_key].append({k: v for k, v in row.items() if k not in ("regime", "algorithm")})

    data_dir = BASE / "data"
    data_dir.mkdir(exist_ok=True)
    with (data_dir / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (data_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "gotoh_exact": ("#1f77b4", "-o", "Gotoh Affine Exact"),
        "sw_linear": ("#d62728", "--s", "SW Linear-Gap Exact"),
        "gotoh_banded16": ("#2ca02c", "-.^", "Gotoh Banded (w=16)"),
        "gotoh_xdrop18": ("#ff7f0e", ":D", "Gotoh X-Drop (X=18)"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), sharex=True)
    for col, (reg_key, reg_title, _) in enumerate(regimes):
        ax_t, ax_r = axes[0, col], axes[1, col]
        for alg_key, (color, fmt, label) in styles.items():
            pts = summary[reg_key][alg_key]
            xs = [p["n"] for p in pts]
            ax_t.plot(xs, [p["median_ms"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
            ax_t.fill_between(xs, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=color, alpha=0.14)
            if alg_key != "sw_linear":
                ax_r.plot(xs, [p["score_ratio_med"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
        ax_t.set_title(reg_title, fontsize=11, fontweight="bold")
        ax_t.set_xscale("log")
        ax_t.set_yscale("log")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_r.set_xscale("log")
        ax_r.set_ylim(0.4, 1.08)
        ax_r.set_xticks(sizes)
        ax_r.set_xticklabels([str(s) for s in sizes])
        ax_r.xaxis.set_minor_formatter(NullFormatter())
        ax_r.set_xlabel("Sequence Length (N bp)")
        ax_r.grid(True, which="both", alpha=0.25)
        if col == 0:
            ax_t.set_ylabel("Runtime (ms, median & IQR)")
            ax_r.set_ylabel("Score / Exact Gotoh Ratio")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945))
    fig.suptitle("Local Biological Alignment: Gotoh Affine-Gap vs Linear SW, Banded & X-Drop (4 instances x 3 repeats)", fontsize=13, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    assets = BASE / "assets"
    assets.mkdir(exist_ok=True)
    fig.savefig(assets / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P02 Alignment benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
