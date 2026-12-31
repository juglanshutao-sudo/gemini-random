"""V2 single-threaded reproducible benchmark for Integer Factorization using CPU process_time."""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.algorithms import (
    factor_fermat,
    factor_pollard_brent,
    factor_pollard_floyd,
    factor_trial_6k,
    is_probable_prime,
)

PALETTE = {
    r"Trial Division ($6k\pm 1$)": ("#0072B2", "o", "-", 4),
    "Fermat Diff-of-Squares": ("#E69F00", "s", "--", 5),
    "Pollard Rho (Floyd)": ("#009E73", "^", "-.", 6),
    "Pollard Rho (Brent Batch)": ("#CC79A7", "D", ":", 7),
}


def _next_prime(x: int) -> int:
    if x <= 2:
        return 2
    if x % 2 == 0:
        x += 1
    while not is_probable_prime(x):
        x += 2
    return x


def _gen_semiprimes(bits: int, count: int, seed: int, regime: str) -> list[tuple[int, int, int]]:
    rng = random.Random(seed)
    out = []
    half = bits // 2
    for _ in range(count):
        if regime == "close_factors":
            base = rng.randint(1 << (half - 1), (1 << half) - 1)
            p = _next_prime(base)
            q = _next_prime(p + rng.randint(2, 64))
        else:
            p = _next_prime(rng.randint(1 << (half - 1), (1 << half) - 1))
            q = _next_prime(rng.randint(1 << (half - 1), (1 << half) - 1))
            while q == p:
                q = _next_prime(q + 2)
        out.append((p * q, min(p, q), max(p, q)))
    return out


def _time_batch(fn, items: list[tuple[int, int, int]], repeats: int = 9, target_ms: float = 15.0) -> dict:
    sink = 0
    for n, _, _ in items[:2]:
        sink ^= fn(n, skip_primality_check=True)[0]

    iters = 1
    while iters < 512:
        probes = []
        for _ in range(3):
            gc.collect()
            was_en = gc.isenabled()
            gc.disable()
            try:
                t0 = time.process_time()
                for _ in range(iters):
                    for n, _, _ in items:
                        sink ^= fn(n, skip_primality_check=True)[0]
                probes.append((time.process_time() - t0) * 1000.0)
            finally:
                if was_en:
                    gc.enable()
        if statistics.median(probes) >= target_ms:
            break
        iters *= 2

    samples_ms = []
    total = iters * len(items)
    for _ in range(repeats):
        gc.collect()
        was_en = gc.isenabled()
        gc.disable()
        try:
            t0 = time.process_time()
            for _ in range(iters):
                for n, _, _ in items:
                    sink ^= fn(n, skip_primality_check=True)[0]
            elapsed_ms = (time.process_time() - t0) * 1000.0 / total
        finally:
            if was_en:
                gc.enable()
        samples_ms.append(elapsed_ms)

    samples_ms.sort()
    p25 = float(np.percentile(samples_ms, 25))
    p50 = float(statistics.median(samples_ms))
    p75 = float(np.percentile(samples_ms, 75))
    return {
        "median_ms": round(p50, 5),
        "p25_ms": round(p25, 5),
        "p75_ms": round(p75, 5),
        "iqr_ms": round(p75 - p25, 5),
        "min_ms": round(samples_ms[0], 5),
        "max_ms": round(samples_ms[-1], 5),
        "iters": iters,
        "checksum_bit": sink & 1,
    }


def run_benchmark() -> dict:
    bit_sizes = [20, 24, 28, 32, 36, 40, 44]
    algos = [
        (r"Trial Division ($6k\pm 1$)", factor_trial_6k, 40, 40),
        ("Fermat Diff-of-Squares", factor_fermat, 32, 44),
        ("Pollard Rho (Floyd)", factor_pollard_floyd, 44, 44),
        ("Pollard Rho (Brent Batch)", factor_pollard_brent, 44, 44),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "clock": "time.process_time",
            "clock_resolution_s": time.get_clock_info("process_time").resolution,
            "single_threaded": True,
            "skip_primality_check_on_known_composites": True,
            "repeats": 9,
            "target_ms": 15.0,
            "bit_sizes": bit_sizes,
            "caps_bits": {
                "balanced_semiprime": {"Trial Division": 40, "Fermat": 32},
                "close_factors": {"Trial Division": 40},
            },
        },
        "regimes": {},
    }

    for regime in ("balanced_semiprime", "close_factors"):
        reg_data = {name: [] for name, _, _, _ in algos}
        for b in bit_sizes:
            items = _gen_semiprimes(b, count=10 if b <= 36 else 6, seed=4402 + b, regime=regime)
            for name, fn, cap_bal, cap_close in algos:
                cap = cap_bal if regime == "balanced_semiprime" else cap_close
                if b > cap:
                    continue
                for n, p_exp, q_exp in items:
                    p, q = fn(n, skip_primality_check=True)
                    assert p * q == n and sorted((p, q)) == [p_exp, q_exp]
                stats = _time_batch(fn, items)
                stats["bits"] = b
                reg_data[name].append(stats)
        results["regimes"][regime] = reg_data

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "assets").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    _plot(results, root / "assets" / "benchmark.png")
    return results


def _plot(results: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0), dpi=160, sharey=True)
    titles = [
        ("balanced_semiprime", r"Balanced Semiprimes ($p, q \sim \sqrt{N}$)"),
        ("close_factors", r"Close-Factor Semiprimes ($|p - q| \leq 64$)"),
    ]
    all_bits = results["meta"]["bit_sizes"]
    for idx, (ax, (reg_key, title)) in enumerate(zip(axes, titles)):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls, zo) in PALETTE.items():
            rows = reg[name]
            if not rows:
                continue
            xs = [r["bits"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            ax.plot(xs, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, zorder=zo,
                    markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(xs, p25, p75, color=color, alpha=0.14, zorder=zo - 2)
        ax.set_yscale("log")
        ax.set_xticks(all_bits)
        ax.set_xticklabels([str(b) for b in all_bits], fontsize=9)
        ax.set_xlabel("Semiprime Bit Length (bits)", fontsize=10)
        if idx == 0:
            ax.set_ylabel("Median CPU Time per Factorization (ms, log)", fontsize=10)
            ax.text(0.03, 0.96, "Capped: Fermat <=32b, Trial <=40b", transform=ax.transAxes,
                    fontsize=8.2, va="top", color="#475569",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cbd5e1", alpha=0.88))
        else:
            ax.text(0.03, 0.96, "Capped: Trial <=40b", transform=ax.transAxes,
                    fontsize=8.2, va="top", color="#475569",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cbd5e1", alpha=0.88))
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.55)
        ax.grid(True, which="minor", linestyle=":", alpha=0.22)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.955), fontsize=9.0)
    fig.suptitle("Integer Factorization Scaling Across Semiprime Regimes (CPU Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("balanced_semiprime", "close_factors"):
        print(f"=== {reg} ===")
        for name, rows in res["regimes"][reg].items():
            if rows:
                r = rows[-1]
                print(f"  {name:30s} ({r['bits']}b): {r['median_ms']:8.5f} ms (IQR {r['iqr_ms']:.5f})")
