"""Benchmark P01: Exact Bareiss vs LU Partial Pivot vs QR Householder vs Unpivoted Gaussian."""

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

from src.det_algos import (
    det_bareiss_exact,
    det_lu_partial_pivot,
    det_qr_householder,
    det_gaussian_no_pivot,
)

BASE = Path(__file__).resolve().parents[1]


def gen_well_cond_int(n: int, rng: random.Random) -> list[list[int]]:
    mat = [[rng.randint(-3, 3) for _ in range(n)] for _ in range(n)]
    for i in range(n):
        mat[i][i] += 5 if rng.random() < 0.5 else -5
    return mat


def gen_near_zero_pivot_int(n: int, rng: random.Random) -> list[list[int]]:
    """Small diagonal entries with large off-diagonal entries to stress unpivoted Gaussian."""
    mat = [[rng.randint(-8, 8) for _ in range(n)] for _ in range(n)]
    for i in range(n):
        mat[i][i] = 1 if (i % 2 == 0) else -1
    return mat


def gen_banded_tridiag_int(n: int, rng: random.Random) -> list[list[int]]:
    mat = [[0] * n for _ in range(n)]
    for i in range(n):
        mat[i][i] = rng.choice([-4, -3, 3, 4])
        if i + 1 < n:
            mat[i][i + 1] = rng.choice([-2, -1, 1, 2])
            mat[i + 1][i] = rng.choice([-2, -1, 1, 2])
    return mat


def run() -> None:
    regimes = [
        ("well_cond", "Diagonally Dominant Int", gen_well_cond_int),
        ("small_pivot", "Small-Pivot Stress Int", gen_near_zero_pivot_int),
        ("banded_tridiag", "Tridiagonal Banded Int", gen_banded_tridiag_int),
    ]
    sizes = [8, 16, 28, 44, 60]
    algos = [
        ("lu_pivot", det_lu_partial_pivot),
        ("qr_householder", det_qr_householder),
        ("gauss_nopivot", det_gaussian_no_pivot),
        ("bareiss_exact", det_bareiss_exact),
    ]
    rows = []
    summary = {}
    for reg_key, _, gen_fn in regimes:
        summary[reg_key] = {k: [] for k, _ in algos}
        for n in sizes:
            mats = [gen_fn(n, random.Random(1000 + n * 31 + inst)) for inst in range(4)]
            exact_dets = [det_bareiss_exact(m) for m in mats]
            for alg_key, fn in algos:
                times = []
                rel_errs = []
                for idx, m in enumerate(mats):
                    ref = exact_dets[idx]
                    for _ in range(3):
                        t0 = time.perf_counter()
                        val = fn(m)
                        times.append((time.perf_counter() - t0) * 1000.0)
                    if alg_key == "bareiss_exact":
                        rel_errs.append(0.0)
                    elif ref == 0:
                        rel_errs.append(abs(float(val)))
                    else:
                        # compute log-safe relative error
                        try:
                            ref_f = float(ref)
                            err = abs(float(val) - ref_f) / abs(ref_f) if math.isfinite(ref_f) and ref_f != 0.0 else 0.0
                        except OverflowError:
                            err = 1.0
                        rel_errs.append(min(err, 1.0))
                times.sort()
                med = statistics.median(times)
                p25 = times[len(times) // 4]
                p75 = times[(3 * len(times)) // 4]
                err_med = statistics.median(rel_errs)
                row = {
                    "regime": reg_key,
                    "n": n,
                    "algorithm": alg_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(p25, 4),
                    "p75_ms": round(p75, 4),
                    "rel_err_med": float(f"{err_med:.3e}"),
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

    # Plot 2 rows: Runtime (top) & Relative Error vs Exact Bareiss (bottom)
    styles = {
        "lu_pivot": ("#1f77b4", "-o", "LU Partial Pivot"),
        "qr_householder": ("#2ca02c", "-.^", "QR Householder"),
        "gauss_nopivot": ("#d62728", "--s", "Gaussian (No Pivot)"),
        "bareiss_exact": ("#9467bd", ":D", "Bareiss Exact Int (0 err)"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), sharex=True)
    for col, (reg_key, reg_title, _) in enumerate(regimes):
        ax_t = axes[0, col]
        ax_e = axes[1, col]
        for alg_key, (color, fmt, label) in styles.items():
            pts = summary[reg_key][alg_key]
            xs = [p["n"] for p in pts]
            ys = [p["median_ms"] for p in pts]
            p25s = [p["p25_ms"] for p in pts]
            p75s = [p["p75_ms"] for p in pts]
            ax_t.plot(xs, ys, fmt, color=color, lw=2.0, ms=5.5, label=label)
            ax_t.fill_between(xs, p25s, p75s, color=color, alpha=0.14)
            if alg_key != "bareiss_exact":
                es = [max(p["rel_err_med"], 1e-16) for p in pts]
                ax_e.plot(xs, es, fmt, color=color, lw=2.0, ms=5.5, label=label)
        ax_t.set_title(reg_title, fontsize=11, fontweight="bold")
        ax_t.set_xscale("log")
        ax_t.set_yscale("log")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_e.set_xscale("log")
        ax_e.set_yscale("log")
        ax_e.set_xticks(sizes)
        ax_e.set_xticklabels([str(s) for s in sizes])
        ax_e.xaxis.set_minor_formatter(NullFormatter())
        ax_e.set_xlabel("Matrix Dimension (N x N)")
        ax_e.grid(True, which="both", alpha=0.25)
        if col == 0:
            ax_t.set_ylabel("Runtime (ms, median & IQR)")
            ax_e.set_ylabel("Relative Error vs Exact Bareiss")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945))
    fig.suptitle("Matrix Determinant: Exact Bareiss vs LU / QR / Unpivoted Gaussian (4 instances x 3 repeats)", fontsize=13, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    assets = BASE / "assets"
    assets.mkdir(exist_ok=True)
    fig.savefig(assets / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 Determinant benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
