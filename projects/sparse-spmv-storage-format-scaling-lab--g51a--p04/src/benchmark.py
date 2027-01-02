"""Benchmark P04 V2: SpMV Runtime, Build Cost & Storage Footprint (CSR vs CSC vs COO vs ELLPACK)."""

from __future__ import annotations
import csv
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from src.spmv_algos import CSRMatrix, CSCMatrix, COOMatrix, ELLPACKMatrix

BASE = Path(__file__).resolve().parents[1]


def gen_5pt_stencil(n: int, rng: random.Random) -> list[tuple[int, int, float]]:
    side = int(math.isqrt(n))
    if side * side != n:
        raise ValueError("n must be a perfect square for 5-point stencil.")
    trips = []
    for r in range(side):
        for c in range(side):
            u = r * side + c
            trips.append((u, u, 4.0 + rng.uniform(-0.1, 0.1)))
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < side and 0 <= nc < side:
                    trips.append((u, nr * side + nc, -1.0))
    return trips


def gen_random_sparse(n: int, rng: random.Random) -> list[tuple[int, int, float]]:
    trips = []
    for r in range(n):
        cols = rng.sample(range(n), min(6, n))
        for c in cols:
            trips.append((r, c, rng.uniform(-1.0, 1.0)))
    return trips


def gen_hub_skewed(n: int, rng: random.Random) -> list[tuple[int, int, float]]:
    trips = []
    hub_cols = min(n, max(20, n // 4))
    for r in range(n):
        deg = hub_cols if r < 3 else 4
        cols = rng.sample(range(n), deg)
        for c in cols:
            trips.append((r, c, rng.uniform(-1.0, 1.0)))
    return trips


def run() -> None:
    regimes = [
        ("stencil_5pt", "5-Point Stencil (Uniform Row NNZ)", gen_5pt_stencil),
        ("random_sparse", "Random Sparse (6 NNZ/row)", gen_random_sparse),
        ("hub_skewed", "Hub-Row Skewed (ELLPACK Trap)", gen_hub_skewed),
    ]
    sizes = [256, 576, 1024, 2025]
    formats = [
        ("csr", CSRMatrix),
        ("csc", CSCMatrix),
        ("coo", COOMatrix),
        ("ellpack", ELLPACKMatrix),
    ]
    rows = []
    summary = {}
    for reg_key, _, gen_fn in regimes:
        summary[reg_key] = {k: [] for k, _ in formats}
        for n in sizes:
            insts = [gen_fn(n, random.Random(4000 + n * 13 + i)) for i in range(4)]
            xs = [[random.Random(99 + i).uniform(-1.0, 1.0) for _ in range(n)] for i in range(4)]
            refs = [COOMatrix(n, n, insts[i]).spmv(xs[i]) for i in range(4)]
            for fmt_key, cls in formats:
                times = []
                build_times = []
                mems = []
                for idx, trips in enumerate(insts):
                    tb0 = time.perf_counter()
                    mat = cls(n, n, trips)
                    build_times.append((time.perf_counter() - tb0) * 1000.0)
                    mems.append(mat.mem_entries())
                    x = xs[idx]
                    # Correctness assertion against COO reference (R2 P1 fix)
                    y_chk = mat.spmv(x)
                    max_diff = max(abs(a - b) for a, b in zip(y_chk, refs[idx]))
                    assert max_diff < 1e-9, f"{fmt_key} mismatch: {max_diff}"
                    for _ in range(5):
                        t0 = time.perf_counter()
                        mat.spmv(x)
                        times.append((time.perf_counter() - t0) * 1000.0)
                times.sort()
                q1, med, q3 = statistics.quantiles(times, n=4)
                b_med = statistics.median(build_times)
                row = {
                    "regime": reg_key,
                    "n": n,
                    "algorithm": fmt_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(q1, 4),
                    "p75_ms": round(q3, 4),
                    "build_ms": round(b_med, 4),
                    "mem_entries_med": int(statistics.median(mems)),
                }
                rows.append(row)
                summary[reg_key][fmt_key].append({k: v for k, v in row.items() if k not in ("regime", "algorithm")})

    data_dir = BASE / "data"
    data_dir.mkdir(exist_ok=True)
    with (data_dir / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (data_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "csr": ("#1f77b4", "-o", "CSR (Mem = CSC)"),
        "csc": ("#2ca02c", "-.^", "CSC (Col Compressed)"),
        "coo": ("#ff7f0e", ":D", "COO (Triplets)"),
        "ellpack": ("#d62728", "--s", "ELLPACK (Padded Rows)"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), sharex=True)
    for col, (reg_key, reg_title, _) in enumerate(regimes):
        ax_t, ax_m = axes[0, col], axes[1, col]
        for fmt_key, (color, fmt, label) in styles.items():
            pts = summary[reg_key][fmt_key]
            xs_p = [p["n"] for p in pts]
            ax_t.plot(xs_p, [p["median_ms"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
            ax_t.fill_between(xs_p, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=color, alpha=0.14)
            ax_m.plot(xs_p, [p["mem_entries_med"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
        ax_t.set_title(reg_title, fontsize=11, fontweight="bold")
        ax_t.set_xscale("log")
        ax_t.set_yscale("log")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_m.set_xscale("log")
        ax_m.set_yscale("log")
        ax_m.set_xticks(sizes)
        ax_m.set_xticklabels([str(s) for s in sizes])
        ax_m.xaxis.set_minor_formatter(NullFormatter())
        ax_m.set_xlabel("Matrix Dimension (N x N)")
        ax_m.grid(True, which="both", alpha=0.25)
        if col == 0:
            ax_t.set_ylabel("SpMV Runtime (ms, Pure Python)")
            ax_m.set_ylabel("Storage Footprint (scalar entries)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945))
    fig.suptitle("Sparse Matrix-Vector Multiplication (Pure Python): CSR vs CSC vs COO vs ELLPACK (4 inst x 5 rep)", fontsize=13, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    assets = BASE / "assets"
    assets.mkdir(exist_ok=True)
    fig.savefig(assets / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P04 V2 SpMV benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
