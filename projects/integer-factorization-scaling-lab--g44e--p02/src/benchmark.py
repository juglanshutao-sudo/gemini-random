"""Single-threaded reproducible benchmark for Integer Factorization algorithms."""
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
    "Trial Division (6k+-1)": ("#0072B2", "o", "-"),
    "Fermat Diff-of-Squares": ("#E69F00", "s", "--"),
    "Pollard Rho (Floyd)": ("#009E73", "^", "-."),
    "Pollard Rho (Brent Batch)": ("#CC79A7", "D", ":"),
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


def _time_batch(fn, items: list[tuple[int, int, int]], repeats: int = 7, target_ms: float = 2.0) -> dict:
    iters = 1
    while True:
        t0 = time.perf_counter()
        for _ in range(iters):
            for n, _, _ in items:
                fn(n)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if dt_ms >= target_ms or iters >= 128:
            break
        iters *= 2

    samples_ms = []
    total = iters * len(items)
    for _ in range(repeats):
        gc.collect()
        was_enabled = gc.isenabled()
        gc.disable()
        try:
            t0 = time.perf_counter()
            for _ in range(iters):
                for n, _, _ in items:
                    fn(n)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0 / total
        finally:
            if was_enabled:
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
    }


def run_benchmark() -> dict:
    # Balanced semiprimes: 20..44 bits (Trial & Fermat capped where intractable, Pollard scales smoothly to 48)
    bal_bits = [20, 24, 28, 32, 36, 40, 44]
    close_bits = [20, 24, 28, 32, 36, 40, 44]
    algos = [
        ("Trial Division (6k+-1)", factor_trial_6k, 40),
        ("Fermat Diff-of-Squares", factor_fermat, 32),  # on balanced, cap at 32; on close_factors, runs all!
        ("Pollard Rho (Floyd)", factor_pollard_floyd, 44),
        ("Pollard Rho (Brent Batch)", factor_pollard_brent, 44),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "single_threaded": True,
            "repeats": 7,
            "bit_sizes": bal_bits,
        },
        "regimes": {},
    }

    for regime, bit_list in (("balanced_semiprime", bal_bits), ("close_factors", close_bits)):
        reg_data = {name: [] for name, _, _ in algos}
        for b in bit_list:
            items = _gen_semiprimes(b, count=6 if b <= 36 else 4, seed=4402 + b, regime=regime)
            for name, fn, max_bal_b in algos:
                if regime == "balanced_semiprime" and b > max_bal_b:
                    continue
                if regime == "close_factors" and name == "Trial Division (6k+-1)" and b > 40:
                    continue
                # Verify correctness on all items
                for n, p_exp, q_exp in items:
                    p, q = fn(n)
                    assert p * q == n and sorted((p, q)) == [p_exp, q_exp], f"{name} failed on {n}"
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
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=160)
    titles = [
        ("balanced_semiprime", "Balanced Random Semiprimes (p, q ~ N^(1/2))"),
        ("close_factors", "Close-Factor Semiprimes (|p - q| <= 64)"),
    ]
    all_bits = results["meta"]["bit_sizes"]
    for ax, (reg_key, title) in zip(axes, titles):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls) in PALETTE.items():
            rows = reg[name]
            if not rows:
                continue
            xs = [r["bits"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            ax.plot(xs, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(xs, p25, p75, color=color, alpha=0.14)
        ax.set_yscale("log")
        ax.set_xticks(all_bits)
        ax.set_xticklabels([str(b) for b in all_bits], fontsize=9)
        ax.set_xlabel("Semiprime Bit Length (bits)", fontsize=10)
        ax.set_ylabel("Median Time per Factorization (ms, log scale)", fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.5)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.99), fontsize=9.2)
    fig.suptitle("Integer Factorization Scaling Across Semiprime Regimes (Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.05)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("balanced_semiprime", "close_factors"):
        print(f"=== {reg} ===")
        for name, rows in res["regimes"][reg].items():
            if rows:
                r = rows[-1]
                print(f"  {name:26s} ({r['bits']}b): {r['median_ms']:8.4f} ms")
