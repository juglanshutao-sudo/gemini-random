"""Single-threaded V2 benchmark for P04 Primality Testing (random primes, IQR, raw Carmichael counts)."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import TESTERS, is_prime_baillie_psw
except ImportError:
    from algorithms import TESTERS, is_prime_baillie_psw

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

PALETTE = {
    "Trial 6k+/-1": "#0072B2",
    "Fermat (bases 2,3,5)": "#E69F00",
    "Det. Miller-Rabin (64b)": "#009E73",
    "Baillie-PSW": "#CC79A7",
}
MARKERS = {
    "Trial 6k+/-1": "o",
    "Fermat (bases 2,3,5)": "s",
    "Det. Miller-Rabin (64b)": "^",
    "Baillie-PSW": "D",
}


def _sample_random_primes(bits: int, count: int, seed: int) -> List[int]:
    """Sample `count` random odd primes uniformly in [2^(bits-1), 2^bits)."""
    rng = random.Random(seed)
    lo = 1 << (bits - 1)
    hi = (1 << bits) - 1
    found = set()
    while len(found) < count:
        cand = rng.randrange(lo | 1, hi, 2)
        if is_prime_baillie_psw(cand)[0]:
            found.add(cand)
    return sorted(found)


BENCH_PRIMES = {b: _sample_random_primes(b, 20, seed=6400 + b) for b in (16, 24, 32, 40, 48, 60)}

CARMICHAEL_NUMBERS = [
    561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841, 29341,
    41041, 46657, 52633, 62745, 63973,
]


def time_batch(fn, nums: List[int], repeats: int = 9) -> Dict:
    t0 = time.perf_counter()
    for x in nums:
        assert fn(x)[0] is True
    probe = time.perf_counter() - t0
    inner = max(1, min(100, int(0.002 / max(probe, 1e-7))))

    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            for _ in range(inner):
                for x in nums:
                    fn(x)
            t1 = time.perf_counter()
            times.append(((t1 - t0) * 1e6) / (len(nums) * inner))
    finally:
        gc.enable()
    times.sort()
    q1 = times[len(times) // 4]
    q3 = times[(3 * len(times)) // 4]
    return {
        "median_us": round(statistics.median(times), 3),
        "p25_us": round(q1, 3),
        "p75_us": round(q3, 3),
        "iqr_us": round(q3 - q1, 3),
        "min_us": round(times[0], 3),
        "max_us": round(times[-1], 3),
    }


def run_benchmark() -> Dict:
    latency_rows = []
    for bits, primes in BENCH_PRIMES.items():
        row = {"bits": bits, "sample_size": len(primes), "testers": {}}
        for name, fn in TESTERS.items():
            if name == "Trial 6k+/-1" and bits > 32:
                row["testers"][name] = None
            else:
                row["testers"][name] = time_batch(fn, primes, repeats=9)
        latency_rows.append(row)

    carmichael_fp = {}
    for name, fn in TESTERS.items():
        fps = [c for c in CARMICHAEL_NUMBERS if fn(c)[0] is True]
        carmichael_fp[name] = {
            "false_positives": len(fps),
            "total": len(CARMICHAEL_NUMBERS),
            "fp_rate_pct": round(100.0 * len(fps) / len(CARMICHAEL_NUMBERS), 2),
            "fooled_examples": fps[:5],
        }

    payload = {
        "benchmark": "P04 Primality Testing (V2 Single-Threaded + Carmichael Stress Test)",
        "env": {"python": sys.version.split()[0], "platform": platform.platform()},
        "latency_scaling": latency_rows,
        "carmichael_adversarial": carmichael_fp,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.3), dpi=150)

    for name in TESTERS:
        xs, ys, lo, hi = [], [], [], []
        for r in payload["latency_scaling"]:
            val = r["testers"][name]
            if val is not None:
                xs.append(r["bits"])
                ys.append(val["median_us"])
                lo.append(val["p25_us"])
                hi.append(val["p75_us"])
        ax1.plot(xs, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
        ax1.fill_between(xs, lo, hi, color=PALETTE[name], alpha=0.14)
    ax1.set_xticks([16, 24, 32, 40, 48, 60])
    ax1.set_yscale("log")
    trial_32 = payload["latency_scaling"][2]["testers"]["Trial 6k+/-1"]["median_us"]
    ax1.annotate("Trial skipped >32b\n(exponential O(sqrt(n)))",
                 xy=(32, trial_32), xytext=(39, trial_32 * 0.6),
                 arrowprops=dict(arrowstyle="->", color="#0072B2", lw=1.1),
                 fontsize=8.5, color="#0072B2")
    ax1.set_title("Panel A: Latency per Random Prime (n=20/bit, IQR Shaded)", fontsize=10.5, pad=10)
    ax1.set_xlabel("Integer bit-length", fontsize=10)
    ax1.set_ylabel(r"Median Latency ($\mu$s / prime, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    names = list(TESTERS.keys())
    fp_rates = [payload["carmichael_adversarial"][n]["fp_rate_pct"] for n in names]
    fp_cnts = [payload["carmichael_adversarial"][n]["false_positives"] for n in names]
    tot = payload["carmichael_adversarial"][names[0]]["total"]
    colors = [PALETTE[n] for n in names]
    bars = ax2.bar(range(len(names)), fp_rates, color=colors, width=0.55, edgecolor="#222222", linewidth=0.8)
    ax2.set_xticks(range(len(names)))
    ax2.set_xticklabels(["Trial\n6k+/-1", "Fermat\n(2,3,5)", "Det.\nMiller-Rabin", "Baillie-\nPSW"], fontsize=9.2)
    ax2.set_ylim(0, 108)
    ax2.set_title("Panel B: Deterministic Stress Test (First 15 Carmichael Numbers)", fontsize=10.5, pad=10)
    ax2.set_ylabel("False-Positive Rate (%)", fontsize=10)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.35)
    for bar, rate, cnt in zip(bars, fp_rates, fp_cnts):
        ax2.text(bar.get_x() + bar.get_width() / 2, rate + 2.5, f"{cnt}/{tot} ({rate:.1f}%)",
                 ha="center", va="bottom", fontsize=9.0, fontweight="bold")

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Primality Testing Benchmark: Latency Scaling & Carmichael Robustness (V2)", fontsize=12.6, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.0)
    fig.subplots_adjust(top=0.79, bottom=0.14, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
    print("P04 V2 benchmark complete.")
