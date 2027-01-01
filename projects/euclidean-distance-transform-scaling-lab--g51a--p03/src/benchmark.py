"""Benchmark P03 V2: 2D Euclidean Distance Transform Scaling Lab."""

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

from src.edt_algos import edt_felzenszwalb, edt_danielsson_4sed, edt_chamfer_3_4, edt_brute_force

BASE = Path(__file__).resolve().parents[1]


def gen_sparse_seeds(n: int, rng: random.Random) -> list[list[int]]:
    g = [[0] * n for _ in range(n)]
    for _ in range(max(4, n // 4)):
        g[rng.randrange(n)][rng.randrange(n)] = 1
    return g


def gen_dense_edges(n: int, rng: random.Random) -> list[list[int]]:
    g = [[0] * n for _ in range(n)]
    for r in range(n):
        for c in range(n):
            if rng.random() < 0.08:
                g[r][c] = 1
    g[0][0] = 1
    return g


def gen_concentric_ring(n: int, rng: random.Random) -> list[list[int]]:
    g = [[0] * n for _ in range(n)]
    cx, cy = n / 2.0, n / 2.0
    r1 = n * 0.25 + rng.uniform(-1.5, 1.5)
    r2 = n * 0.42 + rng.uniform(-1.5, 1.5)
    for r in range(n):
        for c in range(n):
            d = math.hypot(r - cy, c - cx)
            if abs(d - r1) < 0.8 or abs(d - r2) < 0.8:
                g[r][c] = 1
    return g


def err_metrics(a: list[list[float]], b: list[list[float]]) -> tuple[float, float]:
    s = 0.0
    mx = 0.0
    cnt = 0
    for ra, rb in zip(a, b):
        for x, y in zip(ra, rb):
            diff = abs(x - y)
            if diff > mx:
                mx = diff
            s += diff * diff
            cnt += 1
    return (math.sqrt(s / cnt) if cnt else 0.0, mx)


def run() -> None:
    regimes = [
        ("sparse_seeds", "Sparse Random Seeds (O(1/N) density)", gen_sparse_seeds),
        ("dense_8pct", "8% Dense Feature Pixels", gen_dense_edges),
        ("concentric_rings", "Concentric Rings", gen_concentric_ring),
    ]
    sizes = [24, 48, 80, 120]
    algos = [
        ("felzenszwalb_exact", edt_felzenszwalb),
        ("danielsson_4sed", edt_danielsson_4sed),
        ("chamfer_3_4", edt_chamfer_3_4),
        ("brute_force", edt_brute_force),
    ]
    rows = []
    summary = {}
    for reg_key, _, gen_fn in regimes:
        summary[reg_key] = {k: [] for k, _ in algos}
        for n in sizes:
            masks = [gen_fn(n, random.Random(3000 + n * 23 + inst)) for inst in range(4)]
            refs = [edt_felzenszwalb(m) for m in masks]
            for alg_key, fn in algos:
                if alg_key == "brute_force" and n > 48:
                    continue
                fn(masks[0])  # warmup
                times = []
                rmses = []
                max_errs = []
                for idx, m in enumerate(masks):
                    for _ in range(3):
                        t0 = time.perf_counter()
                        out = fn(m)
                        times.append((time.perf_counter() - t0) * 1000.0)
                    r_val, m_val = err_metrics(out, refs[idx])
                    rmses.append(r_val)
                    max_errs.append(m_val)
                times.sort()
                q1, med, q3 = statistics.quantiles(times, n=4)
                row = {
                    "regime": reg_key,
                    "n": n,
                    "algorithm": alg_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(q1, 4),
                    "p75_ms": round(q3, 4),
                    "rmse_med": round(statistics.median(rmses), 5),
                    "max_abs_err_med": round(statistics.median(max_errs), 5),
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
        "felzenszwalb_exact": ("#1f77b4", "-o", "Felzenszwalb Exact O(N)"),
        "danielsson_4sed": ("#2ca02c", "-.^", "Danielsson 4SED (Inlined)"),
        "chamfer_3_4": ("#ff7f0e", ":D", "Chamfer 3-4 (Inlined)"),
        "brute_force": ("#d62728", "--s", "Brute-Force (<=48)"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), sharex=True)
    for col, (reg_key, reg_title, _) in enumerate(regimes):
        ax_t, ax_e = axes[0, col], axes[1, col]
        for alg_key, (color, fmt, label) in styles.items():
            pts = summary[reg_key][alg_key]
            if not pts:
                continue
            xs = [p["n"] for p in pts]
            ax_t.plot(xs, [p["median_ms"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
            ax_t.fill_between(xs, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=color, alpha=0.14)
            if alg_key in ("danielsson_4sed", "chamfer_3_4"):
                ax_e.plot(xs, [p["rmse_med"] for p in pts], fmt, color=color, lw=2.0, ms=5.5, label=label)
        ax_t.set_title(reg_title, fontsize=11, fontweight="bold")
        ax_t.set_xscale("log")
        ax_t.set_yscale("log")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_e.set_xscale("log")
        ax_e.set_ylim(-0.02, None)
        ax_e.set_xticks(sizes)
        ax_e.set_xticklabels([str(s) for s in sizes])
        ax_e.xaxis.set_minor_formatter(NullFormatter())
        ax_e.set_xlabel("Grid Side Length (N x N)")
        ax_e.grid(True, which="both", alpha=0.25)
        if col == 0:
            ax_t.set_ylabel("Runtime (ms, median & IQR)")
            ax_e.set_ylabel("Euclidean RMSE vs Exact (px)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945))
    fig.suptitle("2D Euclidean Distance Transform (Pure Python): Felzenszwalb vs 4SED, Chamfer 3-4 & Brute-Force (4 inst x 3 rep)", fontsize=13, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    assets = BASE / "assets"
    assets.mkdir(exist_ok=True)
    fig.savefig(assets / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P03 V2 EDT benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
