"""Single-threaded benchmark for P04 Primality Testing algorithms + Carmichael adversarial suite."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import statistics
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import TESTERS
except ImportError:
    from algorithms import TESTERS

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

def _generate_verified_primes(bits: int, count: int = 5) -> List[int]:
    """Find the largest `count` verified primes strictly below 2**bits."""
    from src.algorithms import is_prime_miller_rabin
    cand = (1 << bits) - 1
    if cand % 2 == 0:
        cand -= 1
    found = []
    while len(found) < count and cand >= 3:
        if is_prime_miller_rabin(cand)[0]:
            found.append(cand)
        cand -= 2
    return found


BENCH_PRIMES = {b: _generate_verified_primes(b, 5) for b in (16, 24, 32, 40, 48, 60)}

# First 15 Carmichael numbers (all composite!)
CARMICHAEL_NUMBERS = [
    561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841, 29341,
    41041, 46657, 52633, 62745, 63973,
]


def time_batch(fn, nums: List[int], repeats: int = 5) -> float:
    for x in nums:
        assert fn(x)[0] is True
    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            for x in nums:
                fn(x)
            t1 = time.perf_counter()
            times.append(((t1 - t0) * 1e6) / len(nums))  # microseconds per prime
    finally:
        gc.enable()
    return statistics.median(times)


def run_benchmark() -> Dict:
    latency_rows = []
    for bits, primes in BENCH_PRIMES.items():
        row = {"bits": bits, "testers_us": {}}
        for name, fn in TESTERS.items():
            # Trial division at 48/60 bits would take > 10^8 ops; skip cleanly and record None
            if name == "Trial 6k+/-1" and bits > 40:
                row["testers_us"][name] = None
            else:
                row["testers_us"][name] = round(time_batch(fn, primes, repeats=5), 3)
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
        "benchmark": "P04 Primality Testing (Single-Threaded + Carmichael Suite)",
        "latency_scaling": latency_rows,
        "carmichael_adversarial": carmichael_fp,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=150)

    for name in TESTERS:
        xs, ys = [], []
        for r in payload["latency_scaling"]:
            val = r["testers_us"][name]
            if val is not None:
                xs.append(r["bits"])
                ys.append(val)
        ax1.plot(xs, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax1.set_yscale("log")
    ax1.set_title("Panel A: Latency per Confirmed Prime vs Bit-Length", fontsize=11, pad=10)
    ax1.set_xlabel("Integer bit-length", fontsize=10)
    ax1.set_ylabel(r"Median Latency ($\mu$s / prime, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    names = list(TESTERS.keys())
    fp_rates = [payload["carmichael_adversarial"][n]["fp_rate_pct"] for n in names]
    colors = [PALETTE[n] for n in names]
    bars = ax2.bar(range(len(names)), fp_rates, color=colors, width=0.55, edgecolor="#222222", linewidth=0.8)
    ax2.set_xticks(range(len(names)))
    ax2.set_xticklabels(["Trial\n6k+/-1", "Fermat\n(2,3,5)", "Det.\nMiller-Rabin", "Baillie-\nPSW"], fontsize=9.2)
    ax2.set_ylim(0, 105)
    ax2.set_title("Panel B: False-Positive Rate on 15 Carmichael Composites", fontsize=11, pad=10)
    ax2.set_ylabel("False-Positive Rate (%)", fontsize=10)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.35)
    for bar, rate in zip(bars, fp_rates):
        ax2.text(bar.get_x() + bar.get_width() / 2, rate + 2.5, f"{rate:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Primality Testing Benchmark: Latency Scaling & Carmichael Adversarial Robustness", fontsize=12.8, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.0)
    fig.subplots_adjust(top=0.79, bottom=0.14, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    print("P04 benchmark complete:", len(res["latency_scaling"]), "bit-lengths")
